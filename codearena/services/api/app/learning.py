"""Curated learning paths: progress is computed from accepted public practice submissions."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from .db import get_db, utcnow
from .models import Problem, Submission, LearningEnrollment, Bookmark
from .security import current_user
from .services import problem_dict, get_or_404

router = APIRouter(prefix="/api")
PATHS = [
    {
        "slug": "sql-essentials",
        "title": "SQL Essentials",
        "level": "Beginner → Intermediate",
        "minutes": 100,
        "description": "Turn shipment records into useful answers. Build from filtering to analytical queries.",
        "steps": [
            (
                "delivered-shipments",
                "Filter before you project",
                "SELECT chooses columns; WHERE chooses rows. Write down the output columns first, then express the filter. ORDER BY makes a required result order explicit.",
            ),
            (
                "city-volume",
                "Group rows into answers",
                "GROUP BY collects rows that share a key. COUNT counts records, while SUM adds a numeric column. Check whether each output value belongs to a group or a single row.",
            ),
            (
                "partner-revenue",
                "Connect related tables",
                "A join follows a key from one table to another. Decide whether unmatched rows must remain: a LEFT JOIN keeps the left side, while an INNER JOIN requires a match. Aggregate after checking the join's row count.",
            ),
            (
                "ranked-deliveries",
                "Keep rows while ranking",
                "Window functions calculate across related rows without collapsing them. PARTITION BY starts independent groups, and the window's ORDER BY controls the ranking. Think carefully about ties.",
            ),
        ],
    },
    {
        "slug": "coding-foundations",
        "title": "Coding Foundations",
        "level": "Beginner",
        "minutes": 180,
        "description": "Get comfortable with input, loops, arrays, strings, and small data structures.",
        "steps": [
            (
                "array-total",
                "Read, transform, print",
                "Separate parsing from the calculation. Confirm whether the first number is a count or a value. Walk through a tiny input by hand before writing a loop.",
            ),
            (
                "peak-reading",
                "Maintain an invariant",
                "An invariant describes what remains true after each step. Track the best value seen so far and update it when a new reading is better. Include negative-only data in your reasoning.",
            ),
            (
                "reverse-route",
                "Reason about positions",
                "Index i in an array of length n corresponds to n - 1 - i after reversal. Decide whether you need a new sequence or can swap pairs in place.",
            ),
            (
                "mirror-word",
                "Compare from both ends",
                "Two pointers can compare symmetric positions without copying the input. Move them toward each other and stop as soon as the condition fails.",
            ),
            (
                "distinct-devices",
                "Represent uniqueness",
                "A set represents membership without duplicate entries. Compare its average lookup cost with scanning a growing list every time.",
            ),
            (
                "pair-budget",
                "Remember what you have seen",
                "For a current value x and target t, the needed partner is t - x. Consider when a value should be inserted into your lookup structure so an index is not reused.",
            ),
            (
                "bracket-gate",
                "Use last-in, first-out",
                "Nested structures close in reverse opening order. A stack records unfinished openings. Check both an unexpected close and leftover openings at the end.",
            ),
            (
                "range-ledger",
                "Reuse earlier work",
                "A prefix total stores the sum up to a position. Draw how two prefixes isolate a range, and test the first element to avoid an off-by-one error.",
            ),
        ],
    },
    {
        "slug": "algorithm-toolkit",
        "title": "Algorithm Toolkit",
        "level": "Intermediate",
        "minutes": 360,
        "description": "Choose structures and strategies for searching, optimization, graphs, and dynamic programming.",
        "steps": [
            (
                "first-match",
                "Search a monotone space",
                "Binary search halves a sorted search interval. State what the interval contains before choosing inclusive or exclusive bounds. A first-match task requires continuing after a match.",
            ),
            (
                "merge-bookings",
                "Sort to simplify",
                "Sorting intervals by their start makes overlap local. Track the current interval's end, including the case where one interval sits entirely inside another.",
            ),
            (
                "unique-window",
                "Move a valid window",
                "Maintain a contiguous region satisfying the condition. When the next item breaks it, advance the left boundary until the condition holds again. Track the best valid length.",
            ),
            (
                "priority-pick",
                "Keep the best candidates",
                "A heap exposes one extreme efficiently. Decide which extreme you need to remove when the candidate set grows too large, and compare this with sorting once.",
            ),
            (
                "best-streak",
                "Summarize a prefix",
                "Dynamic programming stores just enough information about earlier choices. Ask what the best segment ending here depends on, and distinguish that state from the best segment anywhere.",
            ),
            (
                "stair-sprint",
                "Count smaller subproblems",
                "Define the meaning of one state before writing a recurrence. Enumerate the last move and count the ways to reach its predecessor. Check zero and the smallest positive input.",
            ),
            (
                "campus-paths",
                "Build a table in order",
                "For each cell, list the predecessors that can reach it. Fill the table in an order that guarantees those predecessors are ready. Boundary cells often have simpler rules.",
            ),
            (
                "coin-counter",
                "Make counting choices explicit",
                "Counting combinations and counting sequences are different problems. Your loop order determines whether rearrangements are distinct. Validate with a tiny amount and two coin values.",
            ),
            (
                "delivery-bag",
                "Respect one-use choices",
                "A knapsack state combines a prefix of available items with a capacity. Separate taking an item from skipping it. An in-place optimization must not accidentally reuse the same item.",
            ),
            (
                "network-reach",
                "Explore layer by layer",
                "Breadth-first search uses a queue and visits nodes in layers. Mark a node when you enqueue it to prevent repeated work. Check disconnected components.",
            ),
            (
                "express-delivery",
                "Relax tentative distances",
                "With nonnegative weights, Dijkstra expands the smallest tentative distance. A better route relaxes an edge. A priority queue may contain outdated entries that should be skipped.",
            ),
            (
                "dependency-check",
                "Find a valid ordering",
                "A directed acyclic graph admits an ordering with prerequisites first. Repeatedly remove nodes with no remaining prerequisites; if some nodes cannot be removed, a cycle remains.",
            ),
        ],
    },
]


def solved_ids(db, user):
    return set(
        db.scalars(
            select(Submission.problem_id)
            .join(Problem)
            .where(
                Submission.user_id == user.id,
                Submission.verdict == "ACCEPTED",
                Submission.mode == "submit",
                Submission.assessment_attempt_id.is_(None),
                Problem.visibility == "public",
            )
            .distinct()
        )
    )


def path_view(db, path, user, solved):
    found = {
        p.slug: p
        for p in db.scalars(
            select(Problem).where(Problem.visibility == "public", Problem.slug.in_([s[0] for s in path["steps"]]))
        )
    }
    steps = [
        {"problem": problem_dict(found[slug]), "title": title, "lesson": lesson, "solved": found[slug].id in solved}
        for slug, title, lesson in path["steps"]
        if slug in found
    ]
    return {
        **{k: v for k, v in path.items() if k != "steps"},
        "steps": steps,
        "enrolled": bool(db.get(LearningEnrollment, (user.id, path["slug"]))),
        "completed": sum(s["solved"] for s in steps),
        "total": len(steps),
        "next_slug": next((s["problem"]["slug"] for s in steps if not s["solved"]), None),
    }


@router.get("/learn")
def paths(user=Depends(current_user), db=Depends(get_db)):
    solved = solved_ids(db, user)
    problems = db.scalars(select(Problem).where(Problem.visibility == "public").order_by(Problem.id)).all()
    today = utcnow().date()
    daily = problems[today.toordinal() % len(problems)] if problems else None
    return {
        "paths": [path_view(db, p, user, solved) for p in PATHS],
        "daily_date": str(today),
        "daily": dict(problem_dict(daily), solved=daily.id in solved) if daily else None,
    }


@router.post("/learn/{slug}/enroll")
def enroll_path(slug: str, user=Depends(current_user), db=Depends(get_db)):
    path = next((p for p in PATHS if p["slug"] == slug), None)
    if not path:
        raise HTTPException(404, "Learning path not found")
    if not db.get(LearningEnrollment, (user.id, slug)):
        db.add(LearningEnrollment(user_id=user.id, path_slug=slug))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return path_view(db, path, user, solved_ids(db, user))


@router.get("/bookmarks")
def bookmarks(user=Depends(current_user), db=Depends(get_db)):
    items = db.scalars(
        select(Problem)
        .join(Bookmark)
        .where(Bookmark.user_id == user.id, Problem.visibility == "public")
        .order_by(Bookmark.created_at.desc())
        .limit(500)
    )
    return {"items": [problem_dict(p) for p in items]}


@router.put("/bookmarks/{pid}")
def save_bookmark(pid: int, user=Depends(current_user), db=Depends(get_db)):
    p = get_or_404(db, Problem, pid)
    if p.visibility != "public":
        raise HTTPException(404, "Problem not found")
    if not db.get(Bookmark, (user.id, pid)):
        db.add(Bookmark(user_id=user.id, problem_id=pid))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return {"saved": True}


@router.delete("/bookmarks/{pid}")
def remove_bookmark(pid: int, user=Depends(current_user), db=Depends(get_db)):
    item = db.get(Bookmark, (user.id, pid))
    if item:
        db.delete(item)
        db.commit()
    return {"saved": False}
