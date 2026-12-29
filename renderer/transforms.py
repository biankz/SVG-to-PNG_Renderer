import math

from dataclasses import dataclass

@dataclass(frozen=True)
class Matrix:
    a: float = 1.0
    b: float = 0.0
    c: float = 0.0
    d: float = 1.0
    e: float = 0.0
    f: float = 0.0

    def apply(self, x: float, y: float):
        return (
            self.a * x + self.c * y + self.e,
            self.b * x + self.d * y + self.f
        )

    def __matmul__(self, other: "Matrix") -> "Matrix":
        return Matrix(
            a=self.a * other.a + self.c * other.b,
            b=self.b * other.a + self.d * other.b,
            c=self.a * other.c + self.c * other.d,
            d=self.b * other.c + self.d * other.d,
            e=self.a * other.e + self.c * other.f + self.e,
            f=self.b * other.e + self.d * other.f + self.f
        )

    def determinant(self) -> float:
        return self.a * self.d - self.b * self.c

    def inverse(self) -> "Matrix":
        det = self.determinant()

        if det == 0:
            raise ValueError("Matrix is not invertible")

        return Matrix(
            a=self.d / det,
            b=-self.b / det,
            c=-self.c / det,
            d=self.a / det,
            e=(self.c * self.f - self.d * self.e) / det,
            f=(self.b * self.e - self.a * self.f) / det
        )

    @staticmethod
    def translation(tx: float, ty: float = 0) -> "Matrix":
        return Matrix(e=tx, f=ty)

    @staticmethod
    def scaling(
        sx: float,
        sy: float | None = None
    ) -> "Matrix":

        if sy is None:
            sy = sx

        return Matrix(a=sx, d=sy)

    @staticmethod
    def rotation(angle: float) -> "Matrix":
        radians = math.radians(angle)

        cos_angle = math.cos(radians)
        sin_angle = math.sin(radians)

        return Matrix(
            a=cos_angle,
            b=sin_angle,
            c=-sin_angle,
            d=cos_angle
        )

    @staticmethod
    def skew_x(angle: float) -> "Matrix":
        return Matrix(
            c=math.tan(math.radians(angle))
        )

    @staticmethod
    def skew_y(angle: float) -> "Matrix":
        return Matrix(
            b=math.tan(math.radians(angle))
        )
