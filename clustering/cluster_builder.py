"""
Module contains algorithm to categorize objects into clusters based on their position at 2D-plane.

Author: Ivan Khrop
Date: 06.08.2024
"""

from sklearn.cluster import DBSCAN
import pandas as pd
import numpy as np
from math import ceil

from document_cell.text_block import PDFTextBlock
from pymupdf import Rect

from matplotlib import pyplot as plt

# EPS value --- Point of weakness probably we can find how to optimize it !!!
EPS_VALUE = 3.0
MIN_SAMPLES = 9


def clusterize(data: pd.DataFrame) -> pd.DataFrame:
    """
    Clusterize using DBSCAN algorithm.

    Parameters
    ----------
    data: pd.DataFrame
        Table with two columns [x, y, block_id] for each element.

    Returns
    -------
    pd.DataFrame
        Table with three columns [x, y, block_id, cluster].
    """
    # define DSCAN
    clustering = DBSCAN(
        eps=EPS_VALUE,
        min_samples=MIN_SAMPLES,
        metric="minkowski",
        algorithm="kd_tree",
        p=1,
        n_jobs=-1,
    )

    # cluster points
    clustering.fit(data[["x", "y"]].values)

    # update DataFrame
    data["cluster"] = clustering.labels_

    # in case of configurations
    # investigate_clustering(clustering=clustering, data=data)

    return data


def investigate_clustering(clustering: DBSCAN, data: pd.DataFrame):
    """
    Draw the resulting text spots.

    Keep in mind that spots are mirrored to the y-axis !!!

    Parameters
    ----------
    clustering: DBSCAN
        Results of clustering.
    data: pd.DataFrame
        Dataset that clustering was applied for.
    """
    # draw the results
    labels = clustering.labels_

    # Number of clusters in labels, ignoring noise if present.
    n_clusters_ = len(set(labels)) - (1 if -1 in labels else 0)
    n_noise_ = list(labels).count(-1)

    print("Estimated number of clusters: %d" % n_clusters_)
    print("Estimated number of noise points: %d" % n_noise_)

    unique_labels = set(labels)
    colors = [plt.cm.Spectral(each) for each in np.linspace(0, 1, len(unique_labels))]

    plt.figure(figsize=(10, 10))

    for k, col in zip(unique_labels, colors, strict=True):
        if k == -1:
            # Black used for noise.
            col = [0, 0, 0, 1]

        class_member_mask = labels == k

        xy = data[class_member_mask][["x", "y"]].values
        plt.scatter(xy[:, 0], xy[:, 1], marker=".", color=tuple(col))

    plt.title(f"Estimated number of clusters: {n_clusters_}")
    plt.show()


def cluster_text(blocks: list[PDFTextBlock]) -> list[PDFTextBlock]:
    """
    Organize text blocks in bigger ones.

    Parameters
    ----------
    blocks: list[PDFTextBlock]
        Blocks that must be clusterized.
    """
    # to create a DataFrame
    data: dict[str, list[float | int]] = {"x": list(), "y": list(), "block_id": list()}

    # memorize blocks beacuse wi will find them later
    blocks_memo = dict()

    # go over all blocks -- !!! TODO !!! - Optimitze without inserted loops
    for block in blocks:
        # save points
        for x, y in decompouse_into_points(block.bbox):
            data["x"].append(x)
            data["y"].append(y)
            data["block_id"].append(block.block_id)

        # memorize blocks
        blocks_memo[block.block_id] = block

    # create a dataframe.
    df = pd.DataFrame(data)

    # clusterize
    df = clusterize(data=df)

    # process the results of clustering
    text_block_list = list()
    for cluster in df["cluster"].unique():
        # get data
        cluster_df = df[df["cluster"] == cluster]

        # get bounding box
        x0, x1 = cluster_df["x"].min(), cluster_df["x"].max()
        y0, y1 = cluster_df["y"].min(), cluster_df["y"].max()

        # get all unique blocks
        cluster_blocks: list[PDFTextBlock] = [
            blocks_memo[block_id]
            for block_id in cluster_df["block_id"].unique()
            if block_id in blocks_memo
        ]

        # if no blocks then just skip
        if len(cluster_blocks) == 0:
            continue

        cluster_blocks.sort(key=lambda elem: (elem.bbox.top_left.y, elem.bbox.top_left.x))

        # go over cluster blocks and get text with bounding boxes
        text = " ".join([block.text for block in cluster_blocks])
        for block in cluster_blocks:
            blocks_memo.pop(block.block_id)

        # create a new text block --- !!!! TODO !!! --- Some classification would be nice to differenciate between
        # different text styles and fonts and identify spans that should be left separately
        text_block = PDFTextBlock(
            page=cluster_blocks[0].page_idx,
            text=text,
            block_id=cluster_blocks[0].block_id,
            box=Rect(x0, y0, x1, y1),
            font=cluster_blocks[0].font,
            font_size=cluster_blocks[0].font_size,
            space_margin=cluster_blocks[0].space_margin,
            color=cluster_blocks[0].color,
        )

        # adjust bbox
        # text_block.adjust_bbox()
        # text_block.adjust_font()
        text_block_list.append(text_block)

    text_block_list.sort(key=lambda elem: (elem.bbox.y0, elem.bbox.x0))

    return text_block_list


def decompouse_into_points(rect: Rect, delta: float = 1.0) -> list[tuple[float, float]]:
    """
    Break block into poits.

    Parameters
    ----------
    rect: Rect
        Rectangle that must be decompoused into points.
    delta: float = 0.5
        Delta value in each direction.

    Returns
    -------
    list[tuple[float, float]]
        List of points that are inside the rectangle.
    """
    # number of rows and columns
    n_rows, n_cols = ceil(rect.height / delta), ceil(rect.width / delta)

    # line spacing
    x_coords = np.linspace(start=rect.top_left.x, stop=rect.top_right.x, num=n_cols, endpoint=True)
    y_coords = np.linspace(
        start=rect.top_left.y, stop=rect.bottom_left.y, num=n_rows, endpoint=True
    )

    # get points
    result = [(x, y) for x in x_coords for y in y_coords]

    return result
