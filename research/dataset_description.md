# Data provenance

## Simulated purchases

Run generate.py with NumPy's default generator seeded at 42. The distributed synthetic.csv contains 2,576 purchases for 12 simulated people, starting in January 2025. Income bands are ₹22,000 to ₹115,500 per month. Income scales six purchase distributions and is never a model input. Category probabilities vary by person. Poisson gaps vary by user, including same-day purchases. Amounts use log-normal variation around user and category scales. The simulator has no budget constraint and no real bank records.

The first 90 events are routine by construction. Subsequent steps have a 9.5% chance of injecting a scenario. A spike multiplies a category draw by 4–9, a tiny charge scales it by 0.045, and a burst repeats the last purchase three times that day. Only injected rows have label 1. A large routine purchase can be label 0. A burst can include low-value rows. This is scenario ground truth, not a person's judgment or evidence of crime. demo.csv contains user 5 without research columns. Never use the combined dataset in one personal account.

## Public invoice sample

Chen, D. (2015). [Online Retail](https://doi.org/10.24432/C5BW33). UCI Machine Learning Repository. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The included retail.csv is an adaptation. public_data.py drops missing customer IDs and nonpositive quantities or unit prices, groups by customer and invoice, sums quantity times unit price, uses the earliest invoice timestamp, selects the five customers with most qualifying invoices and replaces customer IDs with local indices. The 724 totals are in GBP. All are coded Retail. No customer names, source IDs or invoice IDs are kept.

Use this as a separate unlabeled transfer check. Do not pool currencies, upload these rows to the INR interface or report classification metrics on them. The sample is concentrated in active shoppers at one seller. Some may be wholesale customers. This cannot validate personal finance accuracy.

To rebuild, download and extract the workbook from [UCI](https://archive.ics.uci.edu/dataset/352/online+retail). From backend in PowerShell run

    .\.venv\Scripts\python.exe public_data.py "$HOME\Downloads\Online Retail.xlsx"
