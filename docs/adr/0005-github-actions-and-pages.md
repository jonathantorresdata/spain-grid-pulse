# 0005 — GitHub Actions as scheduler, GitHub Pages as front end

**Context.** The result should be visible to anyone, updated daily, without servers or bills.

**Decision.** A scheduled GitHub Actions workflow runs the pipeline every morning, keeps bronze between runs with the Actions cache, and publishes a static page (data embedded as JSON, charts with Chart.js) to GitHub Pages. A failed extraction or a failed dbt test fails the workflow, so the page is never rebuilt from bad data.

**Consequences.**
- A public, always-current URL that anyone can open.
- Orchestration is simple (one job, one schedule). Heavier scheduling needs (dependencies between pipelines, backfills, SLAs) are covered in the Airflow project.
