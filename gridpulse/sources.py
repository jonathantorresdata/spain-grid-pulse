"""Catalog of the public APIs the pipeline reads. None of them needs an API key."""

from dataclasses import dataclass

REE_BASE_URL = "https://apidatos.ree.es/es/datos"
OPEN_METEO_BASE_URL = "https://archive-api.open-meteo.com/v1/archive"


@dataclass(frozen=True)
class ReeDataset:
    """One dataset of the Red Eléctrica (REE) public API, requested one month at a time."""

    name: str
    path: str
    time_trunc: str


@dataclass(frozen=True)
class WeatherPoint:
    """A place whose weather explains part of the electricity system."""

    name: str
    latitude: float
    longitude: float
    reason: str


REE_DATASETS = [
    ReeDataset("prices", "mercados/precios-mercados-tiempo-real", "hour"),
    ReeDataset("generation", "generacion/estructura-generacion", "day"),
    ReeDataset("demand", "demanda/evolucion", "day"),
]

WEATHER_POINTS = [
    WeatherPoint("madrid", 40.42, -3.70, "largest demand centre"),
    WeatherPoint("zaragoza", 41.65, -0.89, "Ebro valley wind farms"),
    WeatherPoint("sevilla", 37.39, -5.98, "solar plants in Andalusia"),
    WeatherPoint("lugo", 43.01, -7.56, "Galician wind and hydro"),
]

WEATHER_DAILY_VARIABLES = [
    "temperature_2m_mean",
    "wind_speed_10m_max",
    "shortwave_radiation_sum",
    "precipitation_sum",
]
