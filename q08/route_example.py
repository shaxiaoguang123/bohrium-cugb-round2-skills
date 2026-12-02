"""Generate a small synthetic review workorder in a new directory; run both normal tools."""
import json
import subprocess
import sys
from pathlib import Path
from pptx import Presentation

def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2))

def example(folder):
    folder=Path(folder).resolve()
    folder.mkdir()
    here=Path(__file__).resolve().parent
    deck=Presentation()
    labels={"question":"Does calibration transfer?","details":"Additional control runs","result":"Bench drift fell to 5 mV"}
    texts={"question":"Can this result justify wider use?","details":"The probe was held fixed.","result":"One probe was tested."}
    write(folder/"study.json",{"result":labels["result"],"scope":texts["result"]})
    pages=[]
    for key,title in labels.items():
        slide=deck.slides.add_slide(deck.slide_layouts[1]);slide.shapes.title.text=title;slide.placeholders[1].text=texts[key]
        slide.notes_slide.notes_text_frame.text=texts[key]
        if key=="result":title_shape=slide.shapes.title.shape_id;scope_shape=slide.placeholders[1].shape_id
        pages.append(dict(key=key,title=title,takeaway=title,cues=[
            dict(id=key,seconds=15,required=True,text=texts[key],source="study.json")]))
    deck.save(folder/"draft.pptx")
    cfg=dict(audience="review",total_seconds=60,qa_seconds=15,pages=pages,
             narrative_route=dict(must_speak=["question","result"],profiles={"review":dict(goal="Choose whether to replicate outside the bench.",
                main=["question","result"],backup=["details"],bridges={"question":dict(to="result",text="First inspect the observed residual.",seconds=3)},
                reasons={"question":"Frame the decision.","result":"Bound the primary finding.","details":"Reserve for a control question."})}),
             claim_bindings=[dict(id="result",role="result",page_key="result",shape_id=title_shape,source=dict(file="study.json",pointer="/result",quote=labels["result"])),
                dict(id="scope",role="limit",qualifies="result",page_key="result",shape_id=scope_shape,notes_text=texts["result"],source=dict(file="study.json",pointer="/scope",quote=texts["result"]))],
             qa=[dict(page=3,backup_key="details",question="How far does this extend?",answer="Limited to the probe tested.",source="study.json#/scope")])
    write(folder/"cues.json",cfg)
    subprocess.run([sys.executable,"-B",str(here/"adapt_talk.py"),str(folder/"draft.pptx"),str(folder/"cues.json"),str(folder/"out")],check=True)
    subprocess.run([sys.executable,"-B",str(here/"rehearse.py"),str(folder/"out/talk.pptx"),str(folder/"out/timing.json"),str(folder/"out")],check=True)
    audit=json.loads((folder/"out/time-audit.json").read_text())
    assert audit["talk_seconds"]==33 and audit["planned_buffer_seconds"]==12 and not audit["review"]
    assert "measured_talk_seconds" not in audit
    cfg["total_seconds"]=47;write(folder/"too-short.json",cfg)
    failed=subprocess.run([sys.executable,"-B",str(here/"adapt_talk.py"),str(folder/"draft.pptx"),str(folder/"too-short.json"),str(folder/"failed")],capture_output=True)
    assert failed.returncode and not (folder/"failed/talk.pptx").exists()
    print("Three physical slides, two live pages, source-qualified result, 33s planned plus 15s Q&A and 12s buffer; too-short route rejected.")
if __name__=="__main__":
    example(sys.argv[1])
