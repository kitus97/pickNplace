
import math

MIN_CONFIDENCE = 0.8
X_MIN, X_MAX = 0.2, 0.7
Y_MIN, Y_MAX = -0.3, 0.3
TIE_TOL = 1e-9

class Detection:
    def __init__(
            self,
            id: int, 
            coord_x: float,
            coord_y: float, 
            confidence: float, 
            resolved: bool):
        if not 0 <= confidence <= 1:
            raise ValueError(f"Confidence must be between 0 and 1: condifence {confidence}") 
        self.id = id
        self.coord_x = coord_x
        self.coord_y = coord_y
        self.confidence = confidence
        self.resolved = resolved

    def get_coordinates(self) -> tuple:
        return (self.coord_x, self.coord_y)

def is_candidate(d: Detection) -> bool:
    return (not d.resolved
            and d.confidence >= MIN_CONFIDENCE
            and X_MIN <= d.coord_x <= X_MAX
            and Y_MIN <= d.coord_y <= Y_MAX)


def next_piece(pos: tuple[float, float], detects: list[Detection]) -> int:
    valid_detects = [d for d in detects if is_candidate(d)]
    if not valid_detects: return
    closest = min(math.dist(pos, d.get_coordinates()) for d in valid_detects)
    return min(
        d.id for d in valid_detects
        if math.isclose(math.dist(pos, d.get_coordinates()), closest,
                        rel_tol=0, abs_tol=TIE_TOL)
    )




