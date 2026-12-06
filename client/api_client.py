import json
import urllib.error
import urllib.request


class ApiError(Exception):
    pass


class ApiClient:
    def __init__(self, base_url):
        self.base_url = base_url.rstrip('/')

    def _request(self, path, method='GET', payload=None):
        url = self.base_url + path
        data = None
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode('utf-8')
        request = urllib.request.Request(url, data=data, method=method)
        request.add_header('Accept', 'application/json')
        if data is not None:
            request.add_header('Content-Type', 'application/json')
        try:
            with urllib.request.urlopen(request, timeout=8) as response:
                raw = response.read().decode('utf-8')
                if not raw:
                    return None
                try:
                    return json.loads(raw)
                except json.JSONDecodeError:
                    return raw
        except urllib.error.HTTPError as error:
            raw = error.read().decode('utf-8', errors='replace')
            raise ApiError(self._format_http_error(error.code, raw, error.reason)) from error
        except urllib.error.URLError as error:
            raise ApiError(f'Не удалось подключиться к серверу {self.base_url}: {error.reason}') from error
        except TimeoutError as error:
            raise ApiError('Истекло время ожидания ответа сервера') from error
        except (ValueError, TypeError) as error:
            raise ApiError(f'Не удалось сформировать JSON-запрос: {error}') from error

    @staticmethod
    def _format_http_error(status, raw, reason):
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            body = raw.strip()
        if isinstance(body, dict) and isinstance(body.get('detail'), list):
            messages = []
            for item in body['detail']:
                if isinstance(item, dict):
                    location = ' → '.join(str(value) for value in item.get('loc', []))
                    message = item.get('msg', 'Ошибка валидации')
                    messages.append(f'{location}: {message}' if location else str(message))
            details = '\n'.join(messages) or json.dumps(body, ensure_ascii=False, indent=2)
        elif isinstance(body, (dict, list)):
            details = json.dumps(body, ensure_ascii=False, indent=2)
        else:
            details = str(body)
        return f'HTTP {status}: {details or reason}'

    def check_server(self):
        root = self._request('/')
        spec = self._request('/openapi.json')
        if not isinstance(spec, dict) or not isinstance(spec.get('paths'), dict):
            raise ApiError('Сервер доступен, но не вернул корректную спецификацию OpenAPI')
        expected = {
            '/liang_barski',
            '/liang_barski_multiple',
            '/kirus_bek',
            '/kirus_bek_multiple'
        }
        available = set(spec['paths'])
        missing = sorted(expected - available)
        if missing:
            raise ApiError('В OpenAPI сервера отсутствуют маршруты: ' + ', '.join(missing))
        return {'root': root, 'routes': sorted(expected)}

    @staticmethod
    def _point_payload(point):
        return {'x': float(point[0]), 'y': float(point[1])}

    @classmethod
    def _segment_payload(cls, segment):
        return {
            'start': cls._point_payload((segment[0], segment[1])),
            'end': cls._point_payload((segment[2], segment[3]))
        }

    @classmethod
    def _convex_polygon_payload(cls, points):
        sides = []
        for index, point in enumerate(points):
            next_point = points[(index + 1) % len(points)]
            sides.append({
                'start': cls._point_payload(point),
                'end': cls._point_payload(next_point)
            })
        return {'sides': sides}

    @staticmethod
    def _parse_segment_response(value):
        if not isinstance(value, dict):
            raise ApiError('Сервер вернул результат в неожиданном формате: ожидался объект Segment')
        start = value.get('start')
        end = value.get('end')
        if start is None and end is None:
            return None
        if start is None or end is None:
            raise ApiError('Сервер вернул отрезок только с одной конечной точкой')
        try:
            return (
                float(start['x']),
                float(start['y']),
                float(end['x']),
                float(end['y'])
            )
        except (KeyError, TypeError, ValueError) as error:
            raise ApiError(f'Сервер вернул некорректные координаты отрезка: {error}') from error

    def calculate(self, algorithm, segments, clipper):
        if not segments:
            raise ApiError('Список отрезков пуст')
        if algorithm == 'liang':
            if len(segments) == 1:
                path = '/liang_barski'
                polygon = {
                    'x_min': float(clipper['x_min']),
                    'y_min': float(clipper['y_min']),
                    'x_max': float(clipper['x_max']),
                    'y_max': float(clipper['y_max'])
                }
                payload = {
                    'segment': self._segment_payload(segments[0]),
                    'polygon': polygon
                }
            else:
                path = '/liang_barski_multiple'
                polygon = {
                    'x_min': float(clipper['x_min']),
                    'y_min': float(clipper['y_min']),
                    'x_max': float(clipper['x_max']),
                    'y_max': float(clipper['y_max'])
                }
                payload = {
                    'segments': [self._segment_payload(segment) for segment in segments],
                    'polygon': polygon
                }
        elif algorithm == 'cyrus':
            polygon = self._convex_polygon_payload(clipper)
            if len(segments) == 1:
                path = '/kirus_bek'
                payload = {
                    'segment': self._segment_payload(segments[0]),
                    'polygon': polygon
                }
            else:
                path = '/kirus_bek_multiple'
                payload = {
                    'segments': [self._segment_payload(segment) for segment in segments],
                    'polygon': polygon
                }
        else:
            raise ApiError(f'Неизвестный алгоритм: {algorithm}')

        response = self._request(path, method='POST', payload=payload)
        if len(segments) == 1:
            raw_results = [response]
        else:
            if not isinstance(response, list):
                raise ApiError('Сервер должен вернуть список результатов для нескольких отрезков')
            raw_results = response
        if len(raw_results) != len(segments):
            raise ApiError(
                f'Количество результатов сервера ({len(raw_results)}) не совпадает '
                f'с количеством отправленных отрезков ({len(segments)})'
            )
        clipped = [self._parse_segment_response(item) for item in raw_results]
        return {
            'path': path,
            'request': payload,
            'response': response,
            'clipped': clipped
        }
