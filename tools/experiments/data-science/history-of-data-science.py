"""Numbers for the Library article history-of-data-science.

Every input is a count printed in a historical source; the script only does the arithmetic and
writes the timeline used by tools/figures/history-of-data-science.py.

1. Graunt (1662), Observations upon the Bills of Mortality, ch. 2, paras 12-13 (Hull's 1899
   edition, pp. 349-350): 229,250 deaths of all causes in twenty years, and his estimate that
   "about thirty six per Centum of all quick conceptions died before six years old"; his table
   of survivors, later in the same work, starts from 100 conceptions, 36 dead within six years,
   one alive at 76, with the decades between filled by "mean proportional numbers".
2. Nightingale (1858), Notes on Matters Affecting the Health ... of the British Army, pp. 33-34:
   troops in the Crimea, 1 October 1854 to 31 March 1855, excluding Scutari: 5,359 deaths, 373 from
   wounds, 4,986 from disease, 4,465 of them from zymotic disease (scurvy, cholera, diarrhoea,
   dysentery, fevers). Her text: "near 90 per cent. died from preventible causes alone".
3. Snow (1855), On the Mode of Communication of Cholera, 2nd ed., Table IX: houses supplied and
   cholera deaths in the first seven weeks of the 1854 epidemic, by water company. The printed
   rates per 10,000 houses are 315, 37 and 59; the rates recomputed from the printed counts are
   reported beside them.

Run: python tools/experiments/data-science/history-of-data-science.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import save  # noqa: E402

out = {}

# 1. Graunt
out['graunt'] = {'deaths_20y': 229250, 'pct_dead_before_6': 36, 'life_table_start': 100,
                 'dead_by_6': 36, 'alive_at_76': 1}

# 2. Nightingale
deaths, wounds, disease, zymotic = 5359, 373, 4986, 4465
assert wounds + disease == deaths
ng = {'deaths': deaths, 'wounds': wounds, 'disease': disease, 'zymotic': zymotic,
      'zymotic_share_of_disease': zymotic / disease, 'zymotic_share_of_all': zymotic / deaths,
      'disease_to_wounds': disease / wounds}
out['nightingale'] = ng
print(f"Nightingale: zymotic / disease deaths = {zymotic}/{disease} = {ng['zymotic_share_of_disease']:.3f}; "
      f"of all deaths {ng['zymotic_share_of_all']:.3f}; disease deaths per wound death {ng['disease_to_wounds']:.1f}")

# 3. Snow, Table IX
snow = {}
for name, houses, d, printed in [('Southwark and Vauxhall', 40046, 1263, 315),
                                 ('Lambeth', 26107, 98, 37),
                                 ('Rest of London', 256423, 1422, 59)]:
    rate = d / houses * 10000
    snow[name] = {'houses': houses, 'deaths': d, 'printed_rate': printed, 'recomputed_rate': rate}
    print(f'Snow: {name:24s} {d:5d} deaths / {houses:7d} houses = {rate:6.1f} per 10,000 (printed {printed})')
sv, lb = snow['Southwark and Vauxhall'], snow['Lambeth']
snow['ratio_printed'] = sv['printed_rate'] / lb['printed_rate']
snow['ratio_recomputed'] = sv['recomputed_rate'] / lb['recomputed_rate']
print(f"Snow: ratio Southwark and Vauxhall / Lambeth = {snow['ratio_printed']:.2f} (printed rates), "
      f"{snow['ratio_recomputed']:.2f} (recomputed)")
out['snow'] = snow

# 4. Timeline for the figure: (year, label, row). Each date is cited in the article.
out['timeline'] = [
    (1662, 'Graunt: Bills of Mortality', 0),
    (1855, 'Snow: cholera and water supply', 1),
    (1858, 'Nightingale: army mortality', 0),
    (1962, 'Tukey: "The Future of Data Analysis"', 1),
    (1966, 'Naur: "datalogy"', 0),
    (1974, 'Naur: "data science" (dealing with data)', 1),
    (1993, 'Chambers: "greater statistics"', 0),
    (1997, 'Wu: "Statistics = Data Science?"', 1),
    (2000, 'CRISP-DM 1.0 guide', 0),
    (2001, 'Cleveland: action plan; Breiman: two cultures', 1),
    (2008, 'Patil and Hammerbacher: "data scientist"', 0),
    (2012, 'Davenport and Patil, HBR', 1),
    (2015, 'First U.S. Chief Data Scientist', 0),
    (2017, 'Donoho: "50 Years of Data Science"', 1),
]

save('history-of-data-science', out)
