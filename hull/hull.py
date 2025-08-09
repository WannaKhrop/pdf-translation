"""
Hull to store layout of a page.

Author: Ivan Khrop
Date: 07.08.2024
"""

from hull.cell import ConvexCell
from matplotlib import pyplot as plt

# to compare numbers
EPS = 1e-3


class Hull:
    """
    Convex hull.

    Attributes
    ----------
    start: float
        Starting point of the whole segment.
    end: float
        End point of the whole segment.
    cells: list[ConvexCell]
        List of all cells in the convex hull. Initially only one cell.
    """

    def __init__(self, start: float, end: float):
        """Create a convex hull for segment."""
        self.start = start
        self.end = end
        self.cells = [ConvexCell(start=start, end=end, hight=0.0)]

    def find_cell_for_point(self, point: float) -> int:
        """
        Identify cells index that contains this point.

        Parameters
        ----------
        point: float
            Point to be contained

        Returns
        -------
        int
            Index in the list of all convex cells.
        """
        # check if Convex Hull is responsible for this point
        assert (
            self.start <= point and point < self.end
        ), f"Convex hull has limits {self.start}-{self.end} and can not handle point {point}"

        # just binary search
        left, right = 0, len(self.cells) - 1

        while left < right:
            idx = (left + right) // 2

            if self.cells[idx].contains(point):
                return idx
            elif point < self.cells[idx].start:
                right = idx - 1
            else:
                left = idx + 1

        return left

    def find_segment_highest_point(self, start: float, end: float):
        """
        Find the highest value on this segment.

        Parameters
        ----------
        start: float
            Starting point of a segment.
        end: float
            Endpoint of a segment.
        """
        # find all segments
        idx_start = self.find_cell_for_point(start)
        idx_end = self.find_cell_for_point(end)

        max_value = 0.0
        for i in range(idx_start, idx_end + 1):
            max_value = max(max_value, self.cells[i].hight)

        return max_value

    def insert_segment(self, start: float, end: float, hight: float):
        """
        Add a new segment in Convex Hull.

        Parameters
        ----------
        start: float
            Starting point of a segment.
        end: float
            Endpoint of a segment.
        hight: float
            Hight of this new segment.
        """
        # find all segments concerned
        idx_start = self.find_cell_for_point(start)
        idx_end = self.find_cell_for_point(end)

        # redefinition
        new_segments: list[ConvexCell] = list()

        # just save all segments that were not concerned
        for i in range(0, idx_start):
            new_segments.append(self.cells[i])

        # if a new segment is fully inside an exsting one
        if idx_start == idx_end:
            if self.cells[idx_start].hight < hight:
                # need to split current segment in 3 pieces
                end_cell = ConvexCell(end, self.cells[idx_start].end, self.cells[idx_start].hight)
                middle_cell = ConvexCell(start, end, hight)
                first_cell = ConvexCell(
                    self.cells[idx_start].start, start, self.cells[idx_start].hight
                )

                new_segments.append(first_cell)
                new_segments.append(middle_cell)
                new_segments.append(end_cell)
            else:
                new_segments.append(self.cells[idx_start])
        # if idx_start != idx_end
        else:
            # some processing for start segment only if it is lower !!!
            if self.cells[idx_start].hight < hight:
                # create a new cell
                new_cell = ConvexCell(start, self.cells[idx_start].end, hight)

                # cut the current segment
                self.cells[idx_start].end = start
                new_segments.append(self.cells[idx_start])

                # append new cell
                new_segments.append(new_cell)
            else:
                new_segments.append(self.cells[idx_start])

            # update segments inbetween
            for i in range(idx_start + 1, idx_end):
                if self.cells[i].hight < hight:
                    self.cells[i].hight = hight
                new_segments.append(self.cells[i])

            # update the last segment
            if self.cells[idx_end].hight < hight:
                # create a new cell
                new_cell = ConvexCell(self.cells[idx_end].start, end, hight)
                # append new cell
                new_segments.append(new_cell)

                # cut the current segment
                self.cells[idx_end].start = end
                new_segments.append(self.cells[idx_end])
            else:
                new_segments.append(self.cells[idx_end])

        # put all resting blocks back
        for i in range(idx_end + 1, len(self.cells)):
            new_segments.append(self.cells[i])

        # and funally compress all the blocks in convex hull
        self.cells.clear()
        for cell in new_segments:
            # if cell is large enough
            if cell.length() > EPS:
                # if there are some cells
                if len(self.cells) == 0:
                    self.cells.append(cell)
                elif abs(self.cells[-1].hight - cell.hight) < EPS:
                    self.cells[-1].end = cell.end
                else:
                    self.cells.append(cell)

    def draw(self):
        """Draw a plot of a current convext hull."""
        # cllect data
        x, y = list(), list()
        for cell in self.cells:
            x.append(cell.start)
            x.append(cell.end)
            y.append(cell.hight)
            y.append(cell.hight)

        plt.figure(figsize=(10, 10))
        plt.plot(x, y)

        plt.show()

    def print(self):
        """Print all cells in the current hull state."""
        for cell in self.cells:
            print(cell)


"""
start = 0.0
end = 10.0

hull = Hull(start, end)
hull.draw()
hull.print()

hull.insert_segment(2.0, 5.0, 4.0)
hull.draw()
hull.print()

hull.insert_segment(5.0, 7.0, 2.0)
hull.draw()
hull.print()

hull.insert_segment(6.0, 8.0, 10.0)
hull.draw()
hull.print()

hull.insert_segment(1.0, 2.5, 3.0)
hull.draw()
hull.print()

hull.insert_segment(4.0, 7.0, 3.0)
hull.draw()
hull.print()

hull.insert_segment(0.0, 3.0, 9.0)
hull.draw()
hull.print()

hull.insert_segment(8.0, 9.0, 9.0)
hull.draw()
hull.print()

hull.insert_segment(1.0, 9.0, 1.0)
hull.draw()
hull.print()
"""
