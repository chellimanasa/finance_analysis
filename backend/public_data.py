"""Derive a pseudonymous invoice sample from the UCI workbook."""

import sys, pandas as pd

df = pd.read_excel(sys.argv[1]).dropna(subset=["CustomerID"])
df = df[(df.Quantity > 0) & (df.UnitPrice > 0)].copy()
df["amount"] = df.Quantity * df.UnitPrice
orders = df.groupby(["CustomerID", "InvoiceNo"], as_index=False).agg(
    date=("InvoiceDate", "min"), amount=("amount", "sum")
)
ids = orders.CustomerID.value_counts().head(5).index
orders = orders[orders.CustomerID.isin(ids)].sort_values(["CustomerID", "date"])
orders["user"] = pd.factorize(orders.CustomerID)[0]
orders["category"] = "Retail"
orders[["user", "date", "amount", "category"]].round(2).to_csv(
    "datasets/retail.csv", index=False
)
