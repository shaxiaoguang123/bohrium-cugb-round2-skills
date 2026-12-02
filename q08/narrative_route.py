"""Assemble an audience-approved main route; keep detailed native slides for Q&A."""
import hashlib
import json
import os
import tempfile
from pathlib import Path

from pptx import Presentation


def require(ok, message):
    if not ok:
        raise ValueError(message)


def seconds(n, label, zero=False):
    require(type(n) is int and n >= (0 if zero else 1), "invalid seconds for " + label)
    return n


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2))


def route(prs, spec, src, cfg, out):
    contract = spec["narrative_route"]
    profile = contract["profiles"][spec["audience"]]
    goal = profile["goal"].strip()
    require(goal, "state the decision this audience must make")
    rows = spec["pages"]
    require(len(rows) == len(prs.slides), "plan must cover every original physical slide")
    by_key = {}
    for number, (page, slide) in enumerate(zip(rows, prs.slides), 1):
        key = page["key"]
        require(key and key not in by_key and slide.shapes.title is not None and
                slide.shapes.title.text == page["title"], f"stale or duplicate slide identity on page {number}")
        by_key[key] = (page, slide, number)
    main = profile["main"]
    order = main + profile["backup"]
    require(main and len(order) == len(by_key) and set(order) == set(by_key),
            "main and backup must partition all actual slides exactly once")
    keys = set(main)
    require(set(contract["must_speak"]) <= keys, "core claim or limit moved out of the live talk")
    transitions = profile["bridges"]
    require(set(transitions) == set(main[:-1]), "supply one spoken bridge after each non-final main slide")
    page_for_key = {key: idx for idx, key in enumerate(order, 1)}
    locked = set(contract.get("locked", []))
    require(locked <= set(order), "invalid locked slide key")
    ordered_tags = list(prs.slides._sldIdLst)
    if [by_key[key][2] for key in order] != list(range(1, len(order)+1)):
        require(not prs._element.xpath('.//*[local-name()="sectionLst" or local-name()="custShowLst"]'),
                "ordered sections or custom shows need an explicit migration")
    total = seconds(spec["total_seconds"], "event")
    reserve = seconds(spec["qa_seconds"], "Q&A", True)
    available = total - reserve
    require(available > 0, "no time remaining for the main talk")
    cues = {}
    candidates = []
    required = set()
    prior = set(profile.get("audience_knows", []))
    bridge_cost = 0
    for key in main:
        page = by_key[key][0]
        unseen = set(page.get("requires_concepts", [])) - prior
        require(not unseen, key + " precedes a concept this audience needs: " + ", ".join(sorted(unseen)))
        prior.update(page.get("introduces", []))
        items = page["cues"]
        require(any(c["required"] for c in items), key + " has no core spoken cue")
        for cue in items:
            cid = cue["id"]
            require(cid and cid not in cues and cue["text"].strip() and cue["source"].strip(),
                    "duplicate or empty live cue " + cid)
            seconds(cue["seconds"], cid)
            require(set(cue.get("requires", [])) <= set(cues), "cue prerequisite is missing or too late for " + cid)
            cues[cid] = cue
            if cue["required"]:
                required.add(cid)
            else:
                candidates.append(cid)
        if key in transitions:
            bridge = transitions[key]
            require(bridge["to"] == main[main.index(key)+1] and bridge["text"].strip(), "bridge points to stale successor")
            bridge_cost += seconds(bridge["seconds"], "spoken bridge")
    def closure(cid, result):
        if cid in result:
            return
        result.add(cid)
        for dep in cues[cid].get("requires", []):
            closure(dep, result)
    selected = set()
    for cid in required:
        closure(cid, selected)
    used = bridge_cost + sum(cues[c]["seconds"] for c in selected)
    require(used <= available, f"required speaking cues plus bridges need {used}s; hard limit {available}s")
    for cid in sorted(candidates, key=lambda c: (spec["audience"] not in cues[c].get("audiences", []), -cues[c].get("priority", 0))):
        with_deps = set()
        closure(cid, with_deps)
        cost = sum(cues[c]["seconds"] for c in with_deps - selected)
        if used + cost <= available:
            selected.update(with_deps)
            used += cost
    timing = []
    choices = []
    for key in order:
        page, slide, old = by_key[key]
        live = key in keys
        original_hidden = slide._element.get("show") in ("0", "false", "off")
        if key in locked:
            require(page_for_key[key] == old and original_hidden == (not live), "locked slide visibility or position would change")
        if live:
            kept = [c for c in page["cues"] if c["id"] in selected]
            bridge = transitions.get(key, {})
            notes = "\n".join([c["text"] for c in kept] + ([bridge["text"]] if bridge else []))
            frame = slide.notes_slide.notes_text_frame
            require(frame is not None, "slide lacks editable notes: " + key)
            require(key not in locked or notes == frame.text, "locked notes would change")
            if key not in locked:
                frame.text = notes
            timing.append(dict(page=page_for_key[key], key=key, seconds=sum(c["seconds"] for c in kept)+bridge.get("seconds",0),
                               takeaway=page["takeaway"], source="; ".join(dict.fromkeys(c["source"] for c in kept)),
                               transition=bridge.get("text",""), introduces=page.get("introduces",[]),
                               requires_concepts=page.get("requires_concepts",[])))
        if key not in locked:
            slide._element.set("show", "1" if live else "0")
        require(isinstance(profile["reasons"].get(key),str) and profile["reasons"][key].strip(),
                "missing audience-specific rationale for "+key)
        choices.append(dict(key=key, original=old, page=page_for_key[key], disposition="live" if live else "backup",
                            rationale=profile["reasons"][key], cues=[dict(id=c["id"],included=live and c["id"] in selected,source=c["source"]) for c in page["cues"]]))
    for key in order:
        prs.slides._sldIdLst.append(ordered_tags[by_key[key][2]-1])
    def bind_button(origin,destination,guard):
        require(origin not in locked,"navigation would alter a locked slide")
        slide=by_key[origin][1]
        button=next((sh for sh in slide.shapes if sh.shape_id==guard["shape_id"]),None)
        require(button is not None and button.has_text_frame and button.text==guard["text"] and guard["text"].strip(),
                "stale Q&A navigation button")
        existing=button._element.xpath(".//a:hlinkClick | .//a:hlinkMouseOver")
        target=by_key[destination][1]
        if existing:
            linked=button.click_action.target_slide
            require(linked is not None and linked.slide_id==target.slide_id,"existing button has a different action")
        else:
            button.click_action.target_slide=target
    cards=[]
    for original in spec["qa"]:
        card=dict(original)
        require(type(card["page"]) is int and 1<=card["page"]<=len(rows), "invalid original Q&A reference")
        anchor=rows[card["page"]-1]["key"]
        card["page"]=page_for_key[anchor]
        if "backup_key" in card:
            bk=card["backup_key"]
            require(anchor in keys and bk in profile["backup"], "Q&A must point from a live claim to its backup evidence")
            card["backup_page"]=page_for_key[bk]
            if "navigation" in card:
                nav=card["navigation"]
                bind_button(anchor,bk,nav["open"])
                bind_button(bk,anchor,nav["return"])
        cards.append(card)
    # A site may provide timings for a previous route. Even unchanged text on a
    # different sequence cannot establish the duration of this audience's talk.
    identity=dict(source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),audience=spec["audience"],goal=goal,
                  route=order,notes=[prs.slides[r["page"]-1].notes_slide.notes_text_frame.text for r in timing],
                  timings=timing,qa_reserve=reserve)
    digest=hashlib.sha256(json.dumps(identity,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    prior_run=spec.get("rehearsal_observation",{})
    observed={}
    evidence_source=prior_run.get("source","").strip()
    measurement="no rehearsal observation"
    if prior_run:
        measurement="previous observations require a new rehearsal"
        if prior_run.get("script_sha256")==digest and evidence_source:
            observed=prior_run["seconds_by_key"]
            require(isinstance(observed,dict) and set(observed)<=keys,"unknown measured main slide")
            for row in timing:
                if row["key"] in observed:
                    import math
                    val=observed[row["key"]]
                    require(type(val) in (float,int) and math.isfinite(val) and val>0,"invalid measured duration")
                    row["measured_seconds"]=val
            measurement="matched this exact script and order"
    out.mkdir(parents=True,exist_ok=True)
    require((out/"talk.pptx").resolve()!=src.resolve(),"preserve source deck")
    with tempfile.TemporaryDirectory(dir=out) as name:
        stage=Path(name)
        prs.save(stage/"talk.pptx")
        reopened=Presentation(stage/"talk.pptx")
        for key,slide in zip(order,reopened.slides):
            original=by_key[key][1]
            require(original.slide_id==slide.slide_id and slide.shapes.title.text==by_key[key][0]["title"],"native slide identity changed")
            require((slide._element.get("show") not in ("0","false","off"))==(key in keys),"native slideshow visibility mismatch")
        evidence=[]
        if spec.get("claim_bindings"):
            from claim_route import verify_spoken_sources
            evidence=verify_spoken_sources(stage/"talk.pptx",spec,cfg.parent,page_for_key)
        write(stage/"claim-route.json",evidence)
        write(stage/"choices.json",dict(goal=goal,audience=spec["audience"],available=available,used=used,remaining=available-used,pages=choices,source_evidence=evidence))
        write(stage/"timing.json",dict(slides=timing,route_mode=True,backup_pages=[page_for_key[k] for k in profile["backup"]],
             total_seconds=total,qa_seconds=reserve,qa=cards,deck_sha256=hashlib.sha256((stage/"talk.pptx").read_bytes()).hexdigest(),audience_knows=profile.get("audience_knows",[]),goal=goal,
             script_sha256=digest,measurement_status=measurement,observation_source=evidence_source if observed else None))
        for deliverable in stage.iterdir():
            os.replace(deliverable,out/deliverable.name)
