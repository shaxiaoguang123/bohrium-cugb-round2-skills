"""Resolve numeric sampling positions against source records without imputing y."""
import csv
import math


def x_value(raw, location):
    try:
        value = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid sampling x at {location}: {raw!r}") from exc
    if not math.isfinite(value):
        raise ValueError(f"nonfinite sampling x at {location}")
    return value


def prepare(folder, spec, panel, data_rows):
    sampling = panel["sampling"]
    tokens = sampling.get("missing_values", [])
    if not isinstance(tokens, list) or any(not isinstance(t, str) for t in tokens):
        raise ValueError("missing_values must be a list of literal CSV strings")
    if tokens and not str(sampling.get("source", "")).strip():
        raise ValueError("cite the source defining missing-value codes")
    plan = sampling.get("schedule")
    if not tokens and not plan:
        raise ValueError("sampling needs an actual schedule or declared missing codes")
    result = {}
    if plan:
        with (folder / plan["csv"]).open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            filt = plan.get("where", panel.get("where", {}))
            required = {plan["series"], plan["x"], *filt}
            if not required.issubset(reader.fieldnames or []):
                raise ValueError("missing schedule columns; specify matching condition filters")
            for k, row in enumerate(reader, 1):
                if any(row[name] != value for name, value in filt.items()):
                    continue
                group = row[plan["series"]]
                if not group.strip():
                    raise ValueError(f"blank schedule series at record {k}")
                x = x_value(row[plan["x"]], f"{plan['csv']} record {k}")
                slots = result.setdefault(group, {})
                if x in slots:
                    raise ValueError(f"duplicate scheduled x {x} in series {group}")
                slots[x] = dict(x=x, state="planned_absence", plan_record=k, record=None)
        if not result:
            raise ValueError("no schedule matches panel conditions")
    for k, row in data_rows:
        group = row[spec["series"]]
        if not group.strip():
            raise ValueError(f"blank series at record {k}")
        x = x_value(row[panel["x"]], f"{spec['csv']} record {k}")
        if plan and x not in result.get(group, {}):
            raise ValueError(f"unscheduled observation in {group} at x={x}; reconcile actual schedule")
        slot = result.setdefault(group, {}).setdefault(x, dict(x=x, plan_record=None))
        if slot.get("record") is not None:
            raise ValueError(f"duplicate source records for {group} at x={x}; resolve independent units")
        raw = row[panel["y"]]
        missing = raw in tokens
        if missing:
            uncertainty = panel.get("interval", []) or ([panel["error"]] if panel.get("error") else [])
            if any(row[field] not in ["", *tokens] for field in uncertainty):
                raise ValueError(f"uncertainty supplied for missing measurement at record {k}")
        slot.update(record=k, raw_y=raw, state="reported_missing" if missing else "observed")
    return result


def draw_segments(ax, slots, color, ident):
    runs, current = [], []
    for slot in sorted(slots.values(), key=lambda r: r["x"]):
        if slot["state"] == "observed":
            current.append(slot)
        elif current:
            runs.append(current)
            current = []
    if current:
        runs.append(current)
    segments = []
    for number, run in enumerate(runs, 1):
        if len(run) < 2:
            continue
        name = f"{ident}-segment{number}"
        line, = ax.plot([r["x"] for r in run], [float(r["raw_y"]) for r in run], color=color)
        line.set_gid(name)
        segments.append(dict(id=name, records=[r["record"] for r in run], x=[r["x"] for r in run]))
    return segments


def add_strip(fig, ax, slots_by_group, colors, index, xlabel, label):
    missing = {g: [v for v in slots.values() if v["state"] != "observed"]
               for g, slots in slots_by_group.items()}
    missing = {g: slots for g, slots in missing.items() if slots}
    if not missing:
        return []
    grid = ax.get_subplotspec().subgridspec(2, 1, height_ratios=[4.6, max(.65, .36 * len(missing))], hspace=.06)
    ax.set_subplotspec(grid[0])
    strip = fig.add_subplot(grid[1], sharex=ax)
    ax.tick_params(axis="x", labelbottom=False)
    ax.set_xlabel("")
    for side in ("top", "right", "left"):
        strip.spines[side].set_visible(False)
    strip.set_facecolor("#f1f3f4")
    strip.set_yticks(range(len(missing)), list(missing), fontsize=8)
    strip.tick_params(axis="y", length=0)
    strip.set_ylim(len(missing)-.45, -.55)
    strip.set_xlabel(xlabel)
    strip.set_title(label, fontsize=8, loc="left", pad=2)
    marks = []
    for row, (group, slots) in enumerate(missing.items()):
        for k, slot in enumerate(sorted(slots, key=lambda v: v["x"]), 1):
            ident = f"p{index}-missing{row+1}-{k}"
            artist, = strip.plot(slot["x"], row, marker="x", ms=6, mew=1.6, ls="none", color=colors[group])
            artist.set_gid(ident)
            marks.append(dict(id=ident, series=group, **slot))
    return marks
