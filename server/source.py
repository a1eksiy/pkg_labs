import fastapi
from .algorithms import liang_barski, kirus_bek
from .objects import Segment, ConvexPolygon, RegularPoligon

app = fastapi.FastAPI()




@app.post("/liang_barski")
def calculate_liang_barksi(segment : Segment, polygon : RegularPoligon):
   
    return liang_barski(segment, polygon)


@app.post("/liang_barski_multiple")
def calculate_liang_barski_multiple(segments : list[Segment], polygon : RegularPoligon):
    list_result : list[Segment] = []
    for segment in segments:
        result = liang_barski(segment, polygon)
        list_result.append(result)
    return list_result


@app.post("/kirus_bek")
def calculate_kirus_bek(segment : Segment, polygon : ConvexPolygon):
    return kirus_bek(segment, polygon)


@app.post("/kirus_bek_multiple")
def calculate_kirus_bek_multiple(segments : list[Segment], polygon : ConvexPolygon):
    list_result : list[Segment] = []
    for segment in segments:
        result = kirus_bek(segment, polygon)
        list_result.append(result)
    return list_result    


@app.get("/")
def get_root():
    return "root available"