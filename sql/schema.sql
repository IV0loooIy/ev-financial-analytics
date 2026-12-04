PRAGMA foreign_keys = ON;
CREATE TABLE companies (
 ticker TEXT PRIMARY KEY, name TEXT NOT NULL, local_name TEXT NOT NULL,
 cik TEXT NOT NULL UNIQUE, currency TEXT NOT NULL
);
CREATE TABLE filings (
 id INTEGER PRIMARY KEY, ticker TEXT NOT NULL REFERENCES companies, url TEXT UNIQUE NOT NULL,
 filed TEXT NOT NULL, report_end TEXT NOT NULL
);
CREATE TABLE candidates (
 id INTEGER PRIMARY KEY, filing_id INTEGER NOT NULL REFERENCES filings, metric TEXT NOT NULL,
 start TEXT NOT NULL, end TEXT NOT NULL, currency TEXT NOT NULL, unit TEXT NOT NULL,
 raw_value TEXT NOT NULL, label TEXT NOT NULL, note TEXT NOT NULL, method TEXT NOT NULL,
 amount_m REAL, decision TEXT NOT NULL
);
CREATE TABLE financial_facts (
 ticker TEXT NOT NULL REFERENCES companies, year INTEGER NOT NULL, metric TEXT NOT NULL,
 candidate_id INTEGER NOT NULL UNIQUE REFERENCES candidates, amount_m REAL NOT NULL,
 PRIMARY KEY(ticker,year,metric)
);
CREATE TABLE validation_results (
 id INTEGER PRIMARY KEY, ticker TEXT REFERENCES companies, year INTEGER, rule TEXT,
 status TEXT CHECK(status IN ('pass','review','missing')), detail TEXT NOT NULL
);
