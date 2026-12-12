from decimal import ROUND_HALF_UP
from decimal import Decimal as D

from pydantic import BaseModel, Field, PositiveInt

MATERIALS = {"AL6061": ("MAT-AL", D(18)), "SS304": ("MAT-SS", D(22))}
FINISH = {"anodise": ("FIN-A", D("1.50")), "none": ("FIN-N", D(0))}


class Line(BaseModel, extra="forbid"):
    part: str
    qty: PositiveInt
    mass: D = Field(gt=0)
    cycle: D = Field(gt=0)
    tol: D = Field(gt=0)
    finish: str
    material: str


def price(line: Line):
    if line.tol < D(".02"):
        raise ValueError("No standard machine rate")
    cnc, rate = ("CNC-3", D(2)) if line.tol >= D(".05") else ("CNC-5", D("3.50"))
    mat, kg = MATERIALS[line.material]
    fin, finish = FINISH[line.finish]
    setup = D(250) / line.qty
    cost = line.mass * kg + line.cycle * rate + finish + setup
    discount = 8 if line.qty >= 1000 else 5 if line.qty >= 500 else 0
    net = (cost * (100 - discount) / 75).quantize(D(".01"), rounding=ROUND_HALF_UP)
    return {
        "cost": cost,
        "discount": discount,
        "net": net,
        "total": net * line.qty,
        "machine_rate": rate,
        "kg_rate": kg,
        "finish": finish,
        "setup": setup,
        "rules": [mat, cnc, fin, "SET-1", "MARGIN-1", "VOL-1", "MONEY-1"],
    }
