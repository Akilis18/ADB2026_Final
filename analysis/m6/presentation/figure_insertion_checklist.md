# Manual insertion checklist

Accepted files are in `build/m6/paper-figures/`. Use the PNGs in PowerPoint.
The PDF counterparts retain vector text and linework for inspection.
Sizes below describe the intended width as a fraction of a 16:9 slide.
Insert using fit or contain with aspect ratio locked. Keep the full image.

| Slide | PNG | PDF | Native aspect | Placement and width | Inspect after insertion |
| --- | --- | --- | --- | --- | --- |
| 5 | `01-schema.png` | `01-schema.pdf` | 2.82:1 | Center above text, 90% | Arrows, residual orders, all schema boxes |
| 8 | `02-storage.png` | `02-storage.pdf` | 2.16:1 | Center above exact byte rows, 88% | MiB axes, zero baseline, legend and stacks |
| 9 | `04-redundancy.png` | `04-redundancy.pdf` | 2.16:1 | Center above table, 82–86% | Both measures, scale labels, exact table separate |
| 10 | `06-complexity.png` | `06-complexity.pdf` | 2.06:1 | Center above count strip, 86% | Categories, hatching, S0/S1/S2 legend |
| 11 | `08-latency-sf1.png` | `08-latency-sf1.pdf` | 3.37:1 | Full-width below title, 92–94% | Q01–Q22, log colorbar, × at S0 Q17/Q20 |
| 12 | `11-throughput.png` | `11-throughput.pdf` | 2.16:1 | Center above rate strip, 84–88% | Log axes, ranges, median and dots |
| 13 | `13-tradeoff.png` | `13-tradeoff.pdf` | 2.16:1 | Center above comparison, 86–90% | Both SF panels, allocation and rate axes |
| A1 | `05-native-json.png` | `05-native-json.pdf` | 2.16:1 | Center above three lines, 87% | Serialized/native labels and MiB units |
| A2 | `07-latency-sf001.png` | `07-latency-sf001.pdf` | 3.37:1 | Full-width below title, 92–94% | All query IDs and log colorbar |
| A3 | `09-relative-latency.png` | `09-relative-latency.pdf` | 1.82:1 | Center above legend explanation, 76–80% | Signed scale, both panels, × markers |
| A6 | `12-makespan.png` | `12-makespan.pdf` | 2.16:1 | Center above offered-work counts, 88% | Log seconds, dots, median and observed range |

1. Find the rectangle labeled with the exact PNG name. Insert that PNG from
   the local folder, align it to the rectangle, and remove the placeholder.
2. Check that the accepted art keeps its original colors and legible
   labels at presentation size. The brown slide theme applies to
   surrounding text, lines, and background.
3. Retain the caption and placement guidance from
   [slide content](slide_content.md). Require the timeout explanation
   on Slide 11, range labels on Slide 12, and SF 1 restriction on Slide 13.
4. Confirm that no slides contain invented chart replacements. The
   final [publication manifest](../figure_manifest.json) pins all files.

Figures `03-relative-storage` and `10-completion` remain in the
publication package but have no placement in this deck. Slide 8 states the
relative storage changes and Slide 11 states measured completion. If
Figure 10 is later included, use a separately fingerprinted publication
copy with the axis label “Measured latency attempts.”
