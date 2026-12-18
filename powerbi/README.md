# Power BI dashboard

A two-page Power BI report on the same Walmart weekly-sales data used in the rest of this project
(6,435 store-weeks, 45 stores, Feb 2010 to Oct 2012).

| Page | What it shows |
|---|---|
| **Sales Overview** | Total Sales, Avg Weekly Sales, Holiday Lift % and Number of Stores; weekly sales over time with holiday weeks marked; top 10 stores by total sales; slicers for Year, Store and Week Type |
| **Holiday Impact** | Average weekly sales by holiday against the regular-week average; average weekly sales by month |

![Sales Overview page](screenshots/sales-overview.png)

![Holiday Impact page](screenshots/holiday-impact.png)

## What is in this folder

```
powerbi/
├── WalmartHolidaySales.pbip              # open this one in Power BI Desktop
├── WalmartHolidaySales.SemanticModel/    # data model: Power Query, columns, DAX measures (TMDL)
│   └── definition/
│       ├── expressions.tmdl              # DataFolderUrl parameter (where Walmart.csv is read from)
│       └── tables/Walmart.tmdl           # Power Query steps, columns and measures
├── WalmartHolidaySales.Report/           # report: 2 pages, visuals, colour theme (PBIR)
└── screenshots/                          # the two page images shown in this README
```

It is a Power BI Project (`.pbip`): every part is a plain text file, so changes show up in Git diffs.

## Open it and refresh

1. Install Power BI Desktop (Windows) and pull or download this repository.
2. Double-click `powerbi/WalmartHolidaySales.pbip`.
3. On the Home tab, click **Refresh**. When Power BI asks how to connect to `raw.githubusercontent.com`,
   choose **Anonymous** and click **Connect**. The data loads and every visual fills in.
4. To keep a single file with the data inside, use **File > Save as** and pick **Power BI files (\*.pbix)**.

If Power BI Desktop says the project format is not enabled (older builds only), turn on
**File > Options and settings > Options > Preview features > Power BI Project (.pbip) save option** and
**Store reports using enhanced metadata format (PBIR)**, then restart.

### Reading a local copy of the CSV instead

The `DataFolderUrl` parameter points at `data/` in this repository on GitHub. To read a file on your
own disk: **Home > Transform data**, select the `Walmart` query, open **Advanced Editor**, and replace

```
Web.Contents(DataFolderUrl, [RelativePath = "Walmart.csv"])
```

with

```
File.Contents("C:\path\to\walmart-holiday-decision-science\data\Walmart.csv")
```

then click **Done** and **Close & Apply**.

## Power Query steps (table `Walmart`)

1. Read `Walmart.csv` and promote the first row to headers.
2. `Date` becomes a real date (the file stores it as day-month-year, `dd-MM-yyyy`).
3. `Weekly_Sales` and the other measurements become decimal numbers; `Store` and `Holiday_Flag` become whole numbers.
4. New columns: `Year`, `Month`, `Month Name` (sorted by `Month`), `Week Type` (Holiday or Regular) and
   `Holiday Name`: February is Super Bowl, September is Labor Day, November is Thanksgiving, December is the
   week after Christmas. Regular weeks have the name `None`.

## DAX measures, in plain words

One row of the table is one store in one week. That is why "average" below means the average of one store-week.

| Measure | DAX | In plain words |
|---|---|---|
| **Total Sales** | `SUM ( Walmart[Weekly_Sales] )` | Adds up every sale in whatever is currently selected: all years and stores, or just the ones picked in a slicer. |
| **Avg Weekly Sales** | `AVERAGE ( Walmart[Weekly_Sales] )` | The average sales of one store in one week. It is not the average of the weekly company totals. |
| **Holiday Avg** | `CALCULATE ( [Avg Weekly Sales], Walmart[Week Type] = "Holiday" )` | The same average, but only counting holiday weeks. `CALCULATE` swaps in a new filter (holiday weeks), then runs the calculation. |
| **Regular Avg** | `CALCULATE ( [Avg Weekly Sales], Walmart[Week Type] = "Regular" )` | The same average, but only counting regular weeks. This is the baseline holidays are compared with. |
| **Holiday Lift %** | `DIVIDE ( [Holiday Avg] - [Regular Avg], [Regular Avg] )` | How much higher a holiday store-week is than a regular one, as a percentage of the regular figure. `DIVIDE` returns blank instead of an error if the denominator is zero. |
| **Number of Stores** | `DISTINCTCOUNT ( Walmart[Store] )` | Counts each store number once. A plain count would return 6,435 because every store appears in every week. |
| **Holiday Week Sales** | `CALCULATE ( [Total Sales], Walmart[Week Type] = "Holiday" )` | Helper for the line chart. It equals Total Sales in holiday weeks and is blank otherwise, so only holiday weeks get an amber marker. |

Things worth knowing:

- There is **no year-over-year measure**. 2010 starts in February and 2012 ends in October, so a year-on-year
  comparison would compare partial years.
- The Week Type slicer changes cards such as Total Sales, but not Holiday Lift %. Holiday Avg and Regular Avg
  set the week type themselves, so the slicer cannot change what they count.
- The monthly chart pools the same calendar month across years. January, for instance, only has 2011 and 2012.

## Checking the numbers

`qa/powerbi_reconcile.py` redoes the Power Query steps and the measures in pandas and compares them with the
figures the dashboard should show.

```
python qa/powerbi_reconcile.py
```

| Figure | Value |
|---|---|
| Total Sales | $6,737,218,987 (about $6.74B) |
| Avg Weekly Sales (per store-week) | $1,046,965 |
| Holiday Lift % | 7.84% |
| Number of Stores | 45 |
| Regular-week average | $1,041,256 |

Average weekly sales by holiday, with the lift against the regular-week average:

| Holiday | Avg weekly sales | Weeks in data | vs regular |
|---|---|---|---|
| Thanksgiving | $1,471,273 | 2 | +41.3% |
| Super Bowl | $1,079,128 | 3 | +3.6% |
| Labor Day | $1,042,427 | 3 | +0.1% |
| Week after Christmas | $960,833 | 2 | -7.7% |

The overall 7.84% lift is mostly Thanksgiving. Only ten distinct holiday weeks exist in the data (each
repeated across the 45 stores), so the per-holiday figures rest on two or three weeks each.
