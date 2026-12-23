# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Streamlit (Python 3.13) + SQLite3

## Users

Blood bank staff and lab coordinators managing donor records, blood unit inventory, and hospital blood requests.

## Product Purpose

Provide a straightforward, reliable desktop/web interface to register donors, track blood units by group, validate compatibility when issuing blood, and export inventory reports.

## Positioning

Focused single-clinic blood bank operations tool built with standard Python, SQLite, and Streamlit — zero external database server setup.

## Operating Context

Academic software engineering project (IT301 – Advanced Programming Tools) demonstrated live with CRUD, search, validation, reports, and error handling.

## Capabilities and Constraints

- Full CRUD + search on donors, blood units, and hospital requests in SQLite.
- Compatibility-aware blood issuing and low-stock alerts.
- Input validation (donor age 18–65, unique phone, valid blood group, positive volume).
- CSV export and local activity log file handling.
- Kept concise and readable for live code walkthrough and defense.

## Product Principles

- Keep clinical data scannable: blood group, unit status, and stock counts first.
- Validate early and show clear error or success feedback on every action.
- Prefer direct, simple Python over unnecessary abstraction.
