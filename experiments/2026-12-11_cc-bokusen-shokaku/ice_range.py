"""Static S3 coverage for the 870 point water branch, before enemy targeting."""
from seven_stage import Board, CACHE, cells, read


def candidates(board, grid, ines=(3, 0)):
    # (5,1) is a wall in the base stage, disabled in the selected contract.
    reserved = {(1, 1), (4, 1), (2, 3), (2, 2), (5, 2), (5, 1)}
    allies = {(2, 3), (4, 1), ines}
    targets = {(3, 2), (4, 2), (3, 0), (4, 0)}
    for pos, tile in board.tiles.items():
        if tile["buildableType"] != "RANGED" or pos in reserved:
            continue
        for direction in ("right", "down", "left", "up"):
            area = cells(grid, pos, direction)
            if targets | allies <= area:
                yield pos, direction, area


if __name__ == "__main__":
    board = Board(read(CACHE / "jp-stage.json"))
    grid = read(CACHE / "p1_マントラ.json")["skills"][2]["levels"][-1]["range"]["grid"]
    for ines in [(3, 0), (5, 0)]:
        print("Ines", ines, [(p, d) for p, d, _ in candidates(board, grid, ines)])
