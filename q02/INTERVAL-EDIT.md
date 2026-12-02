# Correct an existing estimate and asymmetric interval

Use the source-edit entry point when a revised data record changes an already drawn observation. Keep both CSV revisions beside the plan. Inspect the original IDs first. Each estimate uses a circle, one vertical line, two horizontal caps and a readout text/tspan in a labelled observation group. The example below uses synthetic voltage measurements.

Run `python source_edit.py original.svg edits.json corrected.svg` and render the final SVG with `python svg_proof.py corrected.svg preview`. Put unrelated observation groups and the axis in `protected`. For example, an edits.json for a B-station correction can contain:

```json
{
  "protected":["gA","axis"],
  "edits":[{
    "id":"markB","source":"revised voltage table, station B","reason":"Correct estimate and 95% confidence limits",
    "interval":{
      "space":"panel","group":"gB","before":"v1.csv","after":"v2.csv",
      "where":{"station":"B"},"key_labels":{"station":"keyB"},
      "columns":{"value":"estimate","low":"lower95","high":"upper95","unit":"unit","kind":"interval"},
      "unit":"mV","unit_label":"unit","kind":"95% CI","kind_label":"uncertainty",
      "ticks":[{"mark":"tick0","label":"ticklabel0"},{"mark":"tick1","label":"ticklabel1"},{"mark":"tick2","label":"ticklabel2"}],
      "stem":"stemB","low_cap":"lowB","high_cap":"highB","readout":"readB",
      "format":"{value} {unit} [{low}, {high}]"
    }
  }]
}
```

The original and revised CSVs use the same column names. At v1 the row could be `B,12,10,16,mV,95% CI` and at v2 `B,15,11,19,mV,95% CI`, under `station,estimate,lower95,upper95,unit,interval`. Records may move between rows. Each key must appear once per source revision and match a label or title in the target group. Bind the unit and interval definition to the visible axis/legend text. Tick labels must be numeric. Select at least three actual tick marks across the data range and their matching labels in the same native linear coordinate system.

The default attached readout follows the change in estimate. For an annotation deliberately fixed in a separate slot within the observation group, set `readout_position` to `fixed`. A format such as `{value:.1f} {unit} [{low:.1f}, {high:.1f}]` preserves a specified display precision. The old label must agree with its source row before any correction.

Inspect corrected.edit-log.json for both source hashes, 1-based data-row positions, mark IDs, calibrated tick locations and final coordinates. The job rejects stale geometry, different uncertainty conventions, mixed coordinate frames, CSS-driven coordinates, out-of-range values and later edits that invalidate the correction. For horizontal, logarithmic, broken-axis, path-only or differently transformed plots, inspect that plot's actual mapping before editing.
