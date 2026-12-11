"""Testes unitarios do motor de roteamento quantico sensorial QRota e correlacao em tempo real."""

from __future__ import annotations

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

        # Simula bug do OSRM demo server retornando 9 min (540s) para 6,37 km a pe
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


if __name__ == "__main__":
    unittest.main()
