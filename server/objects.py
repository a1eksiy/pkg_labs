from dataclasses import dataclass
from pydantic import BaseModel, model_validator


@dataclass
class Point:
    x : float
    y : float


@dataclass
class Pair:
    first : float
    second : float


class Segment(BaseModel):
    start : Point | None = None
    end : Point | None = None

    @model_validator(mode="after")
    def validate_endpoints(self):
        if (self.start is None) != (self.end is None):
            raise ValueError("Both endpoints must either be Point or None")

        return self

    def is_empty(self) -> bool:
        return ((self.start is None) and (self.end is None))

    def __mul__(self, other : "Segment") -> int:
        if self.is_empty(): raise ValueError("Can't nultiply empty vectors.")
        if other.is_empty(): raise ValueError("Can't nultiply empty vectors.")

        v1 = (self.end.x - self.start.x, self.end.y - self.start.y)
        v2 = (other.end.x - other.start.x, other.end.y - other.start.y)

        return v1[0] * v2[1] - v1[1] * v2[0]

    


class RegularPoligon(BaseModel):
    x_min : float
    y_min : float

    x_max : float
    y_max : float


class ConvexPolygon(BaseModel):
    sides : list[Segment]  # c1c2...cNc1

    @model_validator(mode = "after")
    def is_convex(self):
        for i in range(len(self.sides) - 1):
            if(self.sides[i] * self.sides[i + 1] < 0):
                raise ValueError("Polygon must be convex!")
        return self

    @model_validator(mode = "after")
    def is_connected(self):
        first = self.sides[0]
        last = self.sides[ len(self.sides) - 1]

        if(first.start != last.end): raise ValueError("Poligon start / end arent connected!")
        return self
