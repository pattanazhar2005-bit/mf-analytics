# Data Quality Summary - Day 1

## 1. Dataset inventory

| File | Rows | Cols | Nulls | Duplicates |
|---|---|---|---|---|
| 01_fund_master | 40 | 15 | 0 | 0 |
| 02_nav_history | 46000 | 3 | 0 | 0 |
| 03_aum_by_fund_house | 90 | 5 | 0 | 0 |
| 04_monthly_sip_inflows | 48 | 6 | 12 | 0 |
| 05_category_inflows | 144 | 3 | 0 | 0 |
| 06_industry_folio_count | 21 | 6 | 0 | 0 |
| 07_scheme_performance | 40 | 19 | 0 | 0 |
| 08_investor_transactions | 32778 | 13 | 0 | 0 |
| 09_portfolio_holdings | 322 | 8 | 0 | 0 |
| 10_benchmark_indices | 8050 | 3 | 0 | 0 |

## 2. AMFI code validation

- Codes in fund master: 40
- Missing from nav history: 0 []
- Orphan codes in nav history: 0 []
- Duplicate codes in master: 0
- Result: PASS - every master code exists in nav history

## 3. Anomalies (full list in anomalies.csv)

```
                    file                column                                     issue  count severity
          01_fund_master             amfi_code extreme outliers (review, may be genuine)     15     info
          02_nav_history             amfi_code extreme outliers (review, may be genuine)  17250     info
          02_nav_history                   nav extreme outliers (review, may be genuine)   1477     info
  04_monthly_sip_inflows new_sip_accounts_lakh extreme outliers (review, may be genuine)      1     info
  04_monthly_sip_inflows        yoy_growth_pct                               null values     12     high
     05_category_inflows      net_inflow_crore extreme outliers (review, may be genuine)     12     info
   07_scheme_performance             amfi_code extreme outliers (review, may be genuine)     15     info
   07_scheme_performance                  beta extreme outliers (review, may be genuine)      6     info
   07_scheme_performance          sharpe_ratio extreme outliers (review, may be genuine)      5     info
   07_scheme_performance         sortino_ratio extreme outliers (review, may be genuine)      4     info
08_investor_transactions             amfi_code extreme outliers (review, may be genuine)  12324     info
   09_portfolio_holdings             amfi_code extreme outliers (review, may be genuine)    122     info
   09_portfolio_holdings            weight_pct extreme outliers (review, may be genuine)      1     info
```

## 4. My observations

TODO: write 4-6 bullets in your own words.
