import fastapi
from .algorithms import liang_barski, kirus_bek
from .objects import Segment, ConvexPolygon, RegularPoligon

app = fastapi.FastAPI()



@app.post("/liang_barksi")
def calculate_liang_barksi(segment : Segment, polygon : RegularPoligon):
    return liang_barski(segment, polygon)



@app.post("/kirus_bek")
def calculate_kirus_bek(segment : Segment, polygon : ConvexPolygon):
    return kirus_bek(segment, polygon)


@app.get("/")
def get_root():
    return "root available"