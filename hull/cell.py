"""
One cell of hull.

Author: Ivan Khrop
Date: 07.08.2024
"""

# to compare numbers
EPS = 1e-3


class ConvexCell:
    """
    Determines one cell of a convex hull.

    Attributes
    ----------
    start: float
        Starting point of a segment.
    end: float
        End point of a segment.
    hight: float
        Value at this segment.
    """

    start: float
    end: float
    hight: float

    def __init__(self, start: float, end: float, hight: float):
        """Initialize a cell."""
        self.start = start
        self.end = end
        self.hight = hight

    def contains(self, point: float) -> bool:
        """
        Check if point is inside of the segment.

        Parameters
        ----------
        point: float
            Point to be checked.

        Returns
        -------
        bool
            True if start <= point < end.
            False otherwise.
        """
        return self.start <= point and point < self.end

    def length(self) -> float:
        """Find length of this segment."""
        return self.end - self.start

    def __str__(self) -> str:
        """Convert an instance to string."""
        description = f"Start: {self.start}\n"
        description += f"End: {self.end}\n"
        description += f"Hight: {self.hight}\n"

        return description
