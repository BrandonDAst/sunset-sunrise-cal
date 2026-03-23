"""
sun_events.py
Genera un archivo .ics con eventos de amanecer y atardecer
para una ubicación (lat/lon) durante el año en curso.

Dependencias:
    pip install astral icalendar

Uso:
    python3 sunrise-sunset-calendar.py --name "Mexico City" --lat XXXX --lon XXXX --year 2026
"""

import argparse
from datetime import date, timedelta, datetime, timezone
from zoneinfo import ZoneInfo

from astral import LocationInfo
from astral.sun import sun
from icalendar import Calendar, Event
from icalendar.prop import vDatetime


# ──────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────

def get_timezone_from_coords(lat: float, lon: float) -> str:
    """
    Intenta detectar el timezone a partir de las coordenadas.
    Requiere: pip install timezonefinder
    Si no está instalado, devuelve UTC y avisa al usuario.
    """
    try:
        from timezonefinder import TimezoneFinder
        tf = TimezoneFinder()
        tz = tf.timezone_at(lat=lat, lng=lon)
        return tz or "UTC"
    except ImportError:
        print(
            "⚠️  'timezonefinder' no está instalado. Se usará UTC.\n"
            "   Para detectar el timezone automáticamente: pip install timezonefinder\n"
            "   O pásalo manualmente con --timezone (ej. 'Europe/Madrid').\n"
        )
        return "UTC"


def make_event(name: str, dt_utc: datetime, uid_suffix: str) -> Event:
    """Crea un evento de calendario de duración 0 (punto en el tiempo)."""
    event = Event()
    event.add("summary", name)
    event.add("dtstart", vDatetime(dt_utc))
    event.add("dtend", vDatetime(dt_utc))
    event.add("uid", f"{uid_suffix}@sun-events-script")
    return event


# ──────────────────────────────────────────────
# Core
# ──────────────────────────────────────────────

def generate_ics(
    lat: float,
    lon: float,
    location_name: str,
    timezone_str: str,
    output_path: str,
    year: int,
) -> None:
    tz = ZoneInfo(timezone_str)

    location = LocationInfo(
        name=location_name,
        region="",
        timezone=timezone_str,
        latitude=lat,
        longitude=lon,
    )

    cal = Calendar()
    cal.add("prodid", "-//Sun Events Script//EN")
    cal.add("version", "2.0")
    cal.add("calscale", "GREGORIAN")
    cal.add("x-wr-calname", f"☀️ Sol — {location_name}")
    cal.add("x-wr-timezone", timezone_str)

    start = date(year, 1, 1)
    end = date(year, 12, 31)
    current = start
    skipped = 0

    print(f"📍 Ubicación : {location_name} ({lat}, {lon})")
    print(f"🕐 Timezone  : {timezone_str}")
    print(f"📅 Año       : {year}")
    print(f"💾 Archivo   : {output_path}")
    print("⏳ Generando eventos...\n")

    while current <= end:
        try:
            s = sun(location.observer, date=current, tzinfo=tz)

            sunrise_utc = s["sunrise"].astimezone(timezone.utc)
            sunset_utc = s["sunset"].astimezone(timezone.utc)

            date_str = current.strftime("%Y%m%d")

            cal.add_component(
                make_event(
                    name="Amanecer",
                    dt_utc=sunrise_utc,
                    uid_suffix=f"sunrise-{date_str}",
                )
            )
            cal.add_component(
                make_event(
                    name="Atardecer",
                    dt_utc=sunset_utc,
                    uid_suffix=f"sunset-{date_str}",
                )
            )

        except Exception:
            # Puede ocurrir en latitudes extremas (sol de medianoche / noche polar)
            skipped += 1

        current += timedelta(days=1)

    with open(output_path, "wb") as f:
        f.write(cal.to_ical())

    total_days = (end - start).days + 1
    generated = total_days - skipped
    print(f"✅ {generated * 2} eventos generados ({generated} días).")
    if skipped:
        print(f"⚠️  {skipped} días omitidos (fenómeno polar u otro error).")
    print(f"\n🗂  Archivo listo: {output_path}")
    print("   Importa el archivo desde tu app de calendario (Google, Apple, Outlook…)")


# ──────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Genera eventos de amanecer/atardecer en formato .ics."
    )
    parser.add_argument("--lat",  type=float, required=True,  help="Latitud  (ej. 40.4168)")
    parser.add_argument("--lon",  type=float, required=True,  help="Longitud (ej. -3.7038)")
    parser.add_argument("--name", type=str,   default="Mi ubicación",
                        help="Nombre descriptivo de la ubicación")
    parser.add_argument("--timezone", type=str, default=None,
                        help="Timezone IANA (ej. 'Europe/Madrid'). "
                             "Si no se indica, se detecta automáticamente.")
    parser.add_argument("--output", type=str, default=None,
                        help="Nombre del archivo de salida (default: sun_<year>_<name>.ics)")
    parser.add_argument("--year", type=int, default=date.today().year,
                        help="Año a generar (default: año en curso)")

    args = parser.parse_args()

    timezone_str = args.timezone or get_timezone_from_coords(args.lat, args.lon)

    safe_name = args.name.replace(" ", "_")
    output = args.output or f"sun_{safe_name}_{args.year}.ics"

    generate_ics(
        lat=args.lat,
        lon=args.lon,
        location_name=args.name,
        timezone_str=timezone_str,
        output_path=output,
        year=args.year,
    )


if __name__ == "__main__":
    main()

