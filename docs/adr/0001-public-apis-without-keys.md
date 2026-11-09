# 0001 — Public APIs without keys

**Context.** The project needs data that changes every day and explains itself: electricity prices, the generation mix and the weather that drives it.

**Decision.** Use the Red Eléctrica de España public API (`apidatos.ree.es`) for prices, generation by technology and demand, and the Open-Meteo archive API for weather. Neither requires registration or a key.

**Consequences.**
- Anyone can clone and run the project in minutes; there are no secrets to manage.
- The client must be polite and resilient: a pause between requests, retries with exponential backoff, and handling REE's habit of answering temporary failures with HTTP 400.
- REE only serves hourly prices one month at a time and generation and demand by day, which shaped the bronze layout (ADR 0002).
