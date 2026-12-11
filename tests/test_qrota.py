"""Testes unitarios do motor de roteamento quantico sensorial QRota, tempo real e Nuvem Viva."""

from __future__ import annotations

from datetime import date
import unittest

from src.graph_qubo import SensoryWeights, get_urban_commute_routes
from src.qaoa_router import optimize_calm_route
from src.realtime_context import (
    RealtimeWeather,
    build_mascot_message,
    evaluate_osrm_route,
    explain_recommendation,
    format_duration_pt,
    format_km_pt,
    infer_traffic_context,
)
from src.sensory_atmosphere import (
    build_cloud_mascot_state,
    detect_festival,
    detect_southern_season,
    build_pre_walk_checklist,
    compute_calm_journey,
    render_cloud_mascot_svg,
)


class TestQRota(unittest.TestCase):
    def test_qaoa_selects_calmest_urban_route(self) -> None:
        routes = get_urban_commute_routes()
        result = optimize_calm_route(routes, SensoryWeights(), layers=2)
        self.assertEqual(result.selected_route_id, "R3")
        self.assertEqual(result.best_bitstring.count("1"), 1)
        self.assertGreater(result.sensory_reduction_pct, 60.0)
        self.assertIn("OPENQASM 3.0;", result.openqasm3)

    def test_realtime_weather_aqi_traffic_walking_time_and_mascot(self) -> None:
        sunny_peak = RealtimeWeather(
            temperature_c=31.0,
            feels_like_c=33.0,
            humidity_pct=60,
            precipitation_mm=0.0,
            wind_kmh=14.0,
            cloud_cover_pct=15,
            uv_index=8.5,
            is_day=True,
            weather_code=0,
            condition_label="Céu limpo",
            condition_icon="☀️",
            local_time_str="17:45",
            local_hour=17,
            weekday=2,
            is_live=True,
            us_aqi=88,
            pm2_5=28.5,
            air_label="Ar moderado",
        )
        traffic = infer_traffic_context(sunny_peak, hotspot_count=10)
        self.assertEqual(traffic.level, "intenso")
        self.assertIn("Sol forte", traffic.light_label)
        self.assertIn("AQI 88", traffic.reason)

        calm_osrm = {
            "distance": 6370.0,
            "duration": 540.0,
            "geometry": {"coordinates": [[-34.88, -8.05], [-34.89, -8.04]]},
            "legs": [
                {
                    "steps": [
                        {"name": "Rua das Flores", "distance": 3200.0},
                        {"name": "Rua do Parque", "distance": 3170.0},
                    ]
                }
            ],
        }
        busy_osrm = {
            "distance": 6100.0,
            "duration": 500.0,
            "geometry": {"coordinates": [[-34.88, -8.05], [-34.89, -8.04]]},
            "legs": [
                {
                    "steps": [
                        {"name": "Avenida Agamenon Magalhães", "distance": 3050.0},
                        {"name": "Avenida Norte", "distance": 3050.0},
                    ]
                }
            ],
        }
        refuges = [{"name": "Parque da Jaqueira", "kind": "Parque ou praça", "lat": -8.045, "lon": -34.885}]
        hotspots = [{"name": "Semáforo", "kind": "Semáforo / cruzamento", "lat": -8.05, "lon": -34.88}]

        ev_calm = evaluate_osrm_route(0, calm_osrm, refuges, hotspots, sunny_peak, traffic)
        ev_busy = evaluate_osrm_route(1, busy_osrm, [], hotspots, sunny_peak, traffic)

        self.assertGreaterEqual(ev_calm.duration_min, 80)
        self.assertEqual(ev_calm.duration_text, format_duration_pt(ev_calm.duration_min))
        self.assertEqual(ev_calm.distance_text, format_km_pt(6.37))
        self.assertGreater(ev_calm.comfort_score, ev_busy.comfort_score)
        self.assertEqual(len(ev_calm.timeline), 2)
        self.assertEqual(ev_calm.timeline[0].level, "calmo")
        self.assertEqual(ev_busy.timeline[0].level, "atencao")

        explanation = explain_recommendation(ev_calm, [ev_calm, ev_busy], sunny_peak, traffic)
        self.assertTrue(len(explanation) > 20)
        mascot_msg = build_mascot_message(ev_calm, sunny_peak, traffic, len(refuges))
        self.assertIn("Lumi", mascot_msg)

    def test_seasons_festivals_and_living_cloud_mascot(self) -> None:
        self.assertEqual(detect_southern_season(date(2026, 1, 15)).key, "verao")
        self.assertEqual(detect_southern_season(date(2026, 5, 10)).key, "outono")
        self.assertEqual(detect_southern_season(date(2026, 7, 20)).key, "inverno")
        self.assertEqual(detect_southern_season(date(2026, 12, 11)).key, "primavera")

        self.assertEqual(detect_festival(date(2026, 12, 11)).key, "natal")
        self.assertEqual(detect_festival(date(2026, 6, 24)).key, "sao_joao")
        self.assertEqual(detect_festival(date(2026, 4, 2)).key, "abril_azul")

        rainy = RealtimeWeather(
            temperature_c=24.0,
            feels_like_c=25.0,
            humidity_pct=85,
            precipitation_mm=2.5,
            wind_kmh=18.0,
            cloud_cover_pct=90,
            uv_index=2.0,
            is_day=True,
            weather_code=63,
            condition_label="Chuva moderada",
            condition_icon="🌧️",
            local_time_str="14:15",
            local_hour=14,
            weekday=3,
            is_live=True,
        )
        traffic = infer_traffic_context(rainy, hotspot_count=4)
        sample_osrm = {
            "distance": 1500.0,
            "duration": 1200.0,
            "geometry": {"coordinates": [[-34.88, -8.05], [-34.89, -8.04]]},
            "legs": [{"steps": [{"name": "Rua Calma", "distance": 1500.0}]}],
        }
        ev = evaluate_osrm_route(0, sample_osrm, [], [], rainy, traffic)

        cloud_overload = build_cloud_mascot_state(
            profile_name="Mais silêncio",
            emotion_key="sobrecarga",
            weather=rainy,
            traffic=traffic,
            chosen=ev,
            season=detect_southern_season(date(2026, 6, 24)),
            festival=detect_festival(date(2026, 6, 24)),
            refuges_count=2,
        )
        self.assertEqual(cloud_overload.shape, "acolhimento")
        self.assertEqual(cloud_overload.accessory, "fones")
        self.assertEqual(cloud_overload.seasonal_detail, "bandeirinhas")
        self.assertEqual(cloud_overload.expression, "respirando")
        svg = render_cloud_mascot_svg(cloud_overload)
        self.assertIn("<svg", svg)
        self.assertIn("ninoCloudGrad", svg)


    def test_gentle_gamification_and_checklist(self) -> None:
        sunny = RealtimeWeather(
            temperature_c=31.0, feels_like_c=33.0, humidity_pct=55,
            precipitation_mm=0.0, wind_kmh=10.0, cloud_cover_pct=10,
            uv_index=8.0, is_day=True, weather_code=0,
            condition_label="Céu limpo", condition_icon="☀️",
            local_time_str="11:00", local_hour=11, weekday=1, is_live=True,
        )
        checklist = build_pre_walk_checklist(sunny)
        self.assertEqual(len(checklist), 4)
        self.assertTrue(any("Óculos" in label for _, label in checklist))

        journey = compute_calm_journey(
            walks_logged=1,
            pauses_logged=1,
            checklist_done=4,
            checklist_total=4,
            emotion_checked=True,
            routes_compared=True,
        )
        self.assertGreaterEqual(journey.drops, 80)
        self.assertEqual(journey.unlocked_count, 5)
        self.assertEqual(journey.level_name, "Nuvem Serena")

if __name__ == "__main__":
    unittest.main()
