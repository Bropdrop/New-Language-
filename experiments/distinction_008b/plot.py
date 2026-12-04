"""Draw the cumulative cost comparison from the audited prefix invoices, using only SVG."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent


def chart(report):
    rows = report["prefixes"]
    def x(site):
        return 75+site*600/256
    def y(ticks):
        return 198-42*ticks/1_000_000
    body = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 715 400" role="img">',
            '<title>Cumulative surcharge over price-only across the fleet</title>',
            '<desc>Regeneration finishes 2.80 million ticks above price-only. Reuse finishes 2.95 million below.</desc>',
            '<rect width="715" height="400" fill="white"/>',
            '<g font-family="sans-serif" font-size="13" fill="#222">',
            '<text x="75" y="24">Cumulative cost above price-only (millions of ticks)</text>']
    for tick in range(-3,4):
        pos = y(tick*1_000_000)
        body.extend([f'<path d="M75 {pos} H675" stroke="{("#555" if tick==0 else "#ddd")}"/>',
                     f'<text x="62" y="{pos+4}" text-anchor="end">{tick}</text>'])
    body.append(f'<path d="M{x(128)} 48 V338" stroke="#999" stroke-dasharray="3 4"/>')
    body.append(f'<text x="{x(128)+5}" y="59">Contract rollover</text>')
    for key,color,label,lx in (("uncached_total","#944211","Reissue each time",397),
                               ("shared_total","#116082","Reuse certificate",541)):
        points = ["75,198"]
        for row in rows:
            points.append(f"{x(row['site']):.2f},{y(row[key]-row['price_total']):.2f}")
        body.extend([f'<polyline points="{" ".join(points)}" stroke="{color}" stroke-width="2" fill="none"/>',
                     f'<text x="{lx}" y="385" fill="{color}">{label}</text>'])
    for site in (0,32,64,128,192,256):
        body.append(f'<text x="{x(site)}" y="355" text-anchor="middle">{site}</text>')
    body.extend(['<text x="75" y="385">Completed deployments</text>','</g></svg>'])
    return "\n".join(body)+"\n"


if __name__=="__main__":
    report = json.loads((HERE/"evidence/report.json").read_bytes())
    (HERE/"costs.svg").write_text(chart(report))
