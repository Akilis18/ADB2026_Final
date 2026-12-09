"""Draw the accepted S0–S2 table layouts and declared MySQL foreign keys."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import re

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle


ROOT = Path(__file__).resolve().parents[2]
SCHEMAS = {
    "s0": ("sql/variants/s0/schema.sql", "S0 — Nested orders",
           "lines is a JSON array. The DDL does not declare foreign keys on array members."),
    "s1": ("sql/variants/s1/schema.sql", "S1 — Atomic flattened lines",
           "wide_lineitem stores headers for orders with lines; residual_orders preserves the other headers."),
    "s2": ("sql/original/schema.sql", "S2 — Decomposed relational schema",
           "ORDERS stores one header per order. LINEITEM links to ORDERS and the composite PARTSUPP key."),
}
POSITIONS = {
    "region": (0, 0), "nation": (1, 0), "customer": (2, 0),
    "supplier": (1, 9), "part": (1, 20), "partsupp": (3, 15),
    "orders": (3, 0), "nested_orders": (3, 0), "residual_orders": (3, 0),
    "lineitem": (4, 0), "wide_lineitem": (4, 0),
}
ACCENTS = {
    "s0": ("#0072B2", "#e2f0f8", {"nested_orders"}),
    "s1": ("#B87600", "#fff0cf", {"wide_lineitem"}),
    "s2": ("#007C5C", "#e1f3ed", {"orders", "lineitem"}),
}
FK = re.compile(r"FOREIGN KEY \(([^)]+)\)\s+REFERENCES (\w+) \(([^)]+)\)", re.I)


def keys(value):
    return tuple(part.strip() for part in value.split(","))


def schema(path):
    tables, links = {}, []
    text = path.read_text(encoding="utf-8")
    for name, body in re.findall(r"CREATE TABLE (\w+) \(\n(.*?)\n\) ENGINE=", text, re.S):
        columns = re.findall(r"^    `?(\w+)`? [A-Z]+(?:\([\d,]+\))? (?:NOT )?NULL", body, re.M)
        primary = keys(re.search(r"PRIMARY KEY \(([^)]+)\)", body)[1])
        tables[name] = (columns, primary)
        links.extend((name, keys(local), parent, keys(remote)) for local, parent, remote in FK.findall(body))
    if (not tables or text.count("CREATE TABLE") != len(tables)
            or len(re.findall(r" NULL,?$", text, re.M)) != sum(len(columns) for columns, _ in tables.values())
            or text.count("FOREIGN KEY") != len(links)):
        raise ValueError(f"Unparsed SQL definitions in {path}")
    for child, local, parent, remote in links:
        if not set(local).issubset(tables[child][0]) or remote != tables[parent][1]:
            raise ValueError(f"Unexpected FK definition: {child}, {local}, {parent}, {remote}")
    return tables, links


def draw(stage, relative, title, note):
    tables, links = schema(ROOT / relative)
    fig, ax = plt.subplots(figsize=(14, 8.2))
    fig.subplots_adjust(left=.045, right=.965, top=.86, bottom=.14)
    ax.set(xlim=(-.35, 24.1), ylim=(31.7, -1.1))
    ax.axis("off")
    width, stride = 3.65, 5.02
    heights = {name: 1.25 + len(cols) for name, (cols, _) in tables.items()}
    accent, tint, changed = ACCENTS[stage]
    for name, (cols, pk) in tables.items():
        group, y = POSITIONS[name]
        x = group * stride
        ax.add_patch(Rectangle((x, y), width, heights[name], ec="#4b535c", fc="white", lw=.8, zorder=2))
        ax.add_patch(Rectangle((x, y), width, 1.2, ec=accent if name in changed else "#4b535c",
                               fc=tint if name in changed else "#e8edf2", lw=1.2, zorder=3))
        ax.text(x+.13, y+.64, name.upper(), fontsize=12, fontweight="bold", va="center", zorder=4)
        fk = {col: f"FK{index+1}" if len(local) > 1 else "FK"
              for child, local, _, _ in links if child == name for index, col in enumerate(local)}
        for i, col in enumerate(cols):
            primary = ("PK" if len(pk) == 1 else f"PK{pk.index(col)+1}") if col in pk else ""
            key = "/".join(filter(None, (primary, fk.get(col))))
            emphasized = ((stage == "s0" and col == "lines") or
                          (name == "wide_lineitem" and col.startswith("o_")) or
                          (stage == "s2" and name in changed and col in {"o_orderkey", "l_orderkey"}))
            if emphasized:
                ax.add_patch(Rectangle((x+.02, y+1.27+i), width-.04, .92, color=tint, zorder=3))
            shown = col + (" [JSON array]" if name == "nested_orders" and col == "lines" else "")
            ax.text(x+.13, y+1.73+i, shown, fontsize=11, va="center", zorder=4,
                    fontweight="bold" if emphasized else "normal")
            ax.text(x+width-.12, y+1.73+i, key, fontsize=8, ha="right", va="center",
                    color="#305c82", zorder=4)

    def port(name, col, side):
        group, top = POSITIONS[name]
        return group * stride + (width if side == "right" else 0), top+1.73+tables[name][0].index(col)

    for child, local, parent, remote in links:
        pc, _ = POSITIONS[parent]
        cc, _ = POSITIONS[child]
        if pc == cc:
            parent_side = child_side = "right"
            channel = pc*stride+width+.34
        elif pc < cc:
            parent_side, child_side = "right", "left"
            channel = (cc-1)*stride+width+.58
        else:
            raise ValueError(f"Missing routing rule for {child} → {parent}")
        px, py = port(parent, remote[0], parent_side)
        cx, cy = port(child, local[0], child_side)
        # Route from the lower shared PART/SUPPLIER boxes without crossing either table.
        if child == "partsupp":
            channel = px + (.28 if parent == "part" else .72)
        # Move the composite PARTSUPP link clear of the header-to-line link.
        if parent == "partsupp":
            channel += .38
        if child == "wide_lineitem" and parent == "customer":
            # The residual-order table occupies the top lane of the intervening column.
            ax.plot([px, px+.26, px+.26, cx-.32, cx-.32, cx],
                    [py, py, -0.62, -0.62, cy, cy], color="#416b8c", lw=.9, zorder=1)
        else:
            ax.plot([px, channel, channel, cx], [py, py, cy, cy], color="#416b8c", lw=.9, zorder=1)
        ax.plot(px, py, "o", color="#416b8c", ms=3, zorder=5)
        ax.plot(cx, cy, "s", color="#416b8c", ms=3, zorder=5)

    fig.text(.05, .945, title, fontsize=19, fontweight="bold", color="#263746")
    fig.text(.05, .905, f"{len(tables)} tables · {len(links)} declared foreign keys", fontsize=11)
    fig.text(.05, .095, "● referenced key   ■ foreign key     PK primary key   FK foreign key", fontsize=9)
    fig.text(.05, .071, "Numbers identify composite-key positions. Connectors start at the first column of each key.", fontsize=10)
    fig.text(.05, .045, note, fontsize=9)
    fig.text(.05, .02, f"Source: {relative}", fontsize=8, color="#4b535c")
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True)
    metadata = {"CreationDate": None, "ModDate": None}
    manifest = {}
    with PdfPages(args.destination / "schema-diagrams.pdf", metadata=metadata) as collection:
        for stage, (relative, title, note) in SCHEMAS.items():
            fig = draw(stage, relative, title, note)
            fig.savefig(args.destination / f"{stage}-schema.png", dpi=240)
            fig.savefig(args.destination / f"{stage}-schema.pdf", metadata=metadata)
            collection.savefig(fig)
            plt.close(fig)
            manifest[stage] = {
                "ddl": relative,
                "ddl_sha256": fingerprint(ROOT / relative),
                "figures": {f"{stage}-schema.{ext}": fingerprint(args.destination / f"{stage}-schema.{ext}")
                            for ext in ("pdf", "png")},
            }
    manifest["combined_pdf_sha256"] = fingerprint(args.destination / "schema-diagrams.pdf")
    manifest["generator_sha256"] = fingerprint(Path(__file__))
    manifest["command"] = "python analysis/m6/render_schema_diagrams.py build/m6b/schema-figures"
    (args.destination / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                                    encoding="utf-8", newline="\n")


def fingerprint(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


if __name__ == "__main__":
    main()
