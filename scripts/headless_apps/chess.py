"""Positions after single steps, captures, castling and en passant."""
import json
from pathlib import Path


def trial(n):
    moves, board = [
        ("e2e4", "rnbqkbnr/pppppppp/......../......../....P.../......../PPPP.PPP/RNBQKBNR"),
        ("g1f3 b8c6", "r.bqkbnr/pppppppp/..n...../......../......../.....N../PPPPPPPP/RNBQKB.R"),
        ("e2e4 d7d5 e4d5", "rnbqkbnr/ppp.pppp/......../...P..../......../......../PPPP.PPP/RNBQKBNR"),
        ("e2e4 e7e5 g1f3 b8c6 f1c4 g8f6 e1g1",
         "r.bqkb.r/pppp.ppp/..n..n../....p.../..B.P.../.....N../PPPP.PPP/RNBQ.RK."),
        ("e2e4 a7a6 e4e5 d7d5 e5d6", "rnbqkbnr/.pp.pppp/p..P..../......../......../......../PPPP.PPP/RNBQKBNR"),
    ][n]
    return {"files": {"Züge.txt": moves, "other": "keep"},
            "values": {"source": "Züge.txt", "target": "Board.txt"},
            "expect": [{"file": "Board.txt", "is": "equals", "text": board.replace("/", "\n") + "\n"}]}


folder = Path("cards/macos/chess")
folder.mkdir(exist_ok=True)
actions, plan = [], {}
mode = "position"
de = "Schachzüge prüfen und Brettstellung speichern"
en = "check chess moves and save board position"
actions.append({"id": mode, "capability": "chess." + mode, "effect": "write",
                "on_existing": "fail", "title": de, "intents": {"de": [de], "en": [en]},
                "params": {"source": {"type": "input_file", "kind": "file"},
                           "target": {"type": "output_file", "kind": "file"}},
                "routes": [{"id": "cli", "kind": "cli", "tool": "chess-board",
                            "stdout": "{target}", "args": [mode, "{source}"]}]})
negative = trial(0)
negative["files"]["Züge.txt"] = "e2e5"
negative.update(refused=True, expect=[{"file": "Board.txt", "is": "absent"}])
plan[mode] = {"positive": [trial(n) for n in range(5)], "negative": negative}
card = {"format": "kb-appcard/2", "id": "macos.com.apple.chess", "version": 1,
        "platform": "macos", "app": {"id": "com.apple.Chess",
                                     "name": "Chess"},
        "compat": {"builds": [{"version": "0", "build": "0"}], "archs": ["x86_64"],
                   "locales": ["de"]}, "layers": [], "actions": actions,
        "origin": {"author": "KiraBridge App Atlas", "sources": ["Chess 3.18 Sjeng force mode"]}}
for key, data in (("card", card), ("plan", plan)):
    (folder / f"{key}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
