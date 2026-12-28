"""Draw a scalable chart from exact tie counts, no external libraries needed."""
def render(data):
    assert all(row["ties"] + row["group_wins"] == 81 and row["beam_wins"] == 0
               for row in data)
    teal, orange = "#126D68", "#F2AA56"
    svg = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 482" width="640" height="482" role="img" aria-labelledby="title desc">
<title id="title">Group search and tuned beam tied on all 81 variants at a cap of 1,024</title>
<desc id="desc">Among 27 synthetic maps with three variants, the methods tied on 21 at cap 64, 75 at cap 256 and all 81 at cap 1,024. Group search won the other comparisons. Tied scores did not require equal work.</desc>
<style>text{font-family:Inter,Arial,sans-serif;fill:#19283a;font-size:21px;font-variant-numeric:tabular-nums}.b{font-weight:700}.small{font-size:19px;fill:#43556A}.title{font-weight:700;font-size:30px}</style>
<rect width="640" height="482" fill="#fff"/>
<text x="24" y="43" class="title">The beam caught up at 1,024</text>
<text x="24" y="76" class="small">27 synthetic maps × 3 variants per search limit</text>
<rect x="24" y="105" width="20" height="20" rx="3" fill="#126D68"/>
<text x="54" y="122">Equal score</text>
<rect x="221" y="105" width="20" height="20" rx="3" fill="#F2AA56"/>
<text x="251" y="122">Group search won</text>
<text x="24" y="169" class="small">Cap</text>
<text x="109" y="169" class="small">Outcomes across 81 variants</text>
<text x="616" y="169" text-anchor="end" class="small">Ties</text>''']
    for i, row in enumerate(data):
        y = 188 + 62*i
        width = 5*row["ties"]
        svg.append(f'''<text class="b" x="24" y="{y+28}">{row["cap"]:,}</text>
<rect x="109" y="{y}" width="{width}" height="39" fill="{teal}"/>
<rect x="{109+width}" y="{y}" width="{405-width}" height="39" fill="{orange}"/>
<text class="b" x="616" y="{y+28}" text-anchor="end">{row["ties"]} / 81</text>''')
    last = data[-1]
    svg.append(f'''<path d="M24 377H616" stroke="#C6D1DC"/>
<text x="24" y="412" class="b">Equal reward took different amounts of work.</text>
<text x="24" y="444" class="small">At 1,024, group search scored {last["group_evals"]:.2f} subsets on average.</text>
<text x="24" y="469" class="small">The tuned beam scored {last["beam_evals"]:.2f}. Neither adapted to replies.</text>
</svg>''')
    return "\n".join(svg) + "\n"
