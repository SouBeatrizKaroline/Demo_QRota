"""Testes unitarios do motor de roteamento quantico sensorial QRota e correlacao em tempo real."""

from __future__ import annotations

import unittest

from src.graph_qubo import SensoryWeights, get_urban_commute_routes
from src.qaoa_router import optimize_calm_route
from src.realtime_context import (
    RealtimeWeather,
    evaluate_osrm_route,
    explain_recommendation,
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

    def test_realtime_weather_and_traffic_correlation(self) -> None:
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
        )
        traffic = infer_traffic_context(sunny_peak, hotspot_count=10)
        self.assertEqual(traffic.level, "intenso")
        self.assertIn("Sol forte", traffic.light_label)

        calm_osrm = {
            "distance": 1250.0,
            "duration": 960.0,
            "geometry": {"coordinates": [[-34.88, -8.05], [-34.89, -8.04]]},
            "legs": [{"steps": [{"name": "Rua das Flores"}, {"name": "Rua do Parque"}]}],
        }
        busy_osrm = {
            "distance": 1100.0,
            "duration": 840.0,
            "geometry": {"coordinates": [[-34.88, -8.05], [-34.89, -8.04]]},
            "legs": [{"steps": [{"name": "Avenida Agamenon Magalhães"}, {"name": "Avenida Norte"}]}],
        }
        refuges = [{"name": "Parque da Jaqueira", "kind": "Parque ou praça", "lat": -8.045, "lon": -34.885}]
        hotspots = [{"name": "Semáforo", "kind": "Semáforo / cruzamento", "lat": -8.05, "lon": -34.88}]

        ev_calm = evaluate_osrm_route(0, calm_osrm, refuges, hotspots, sunny_peak, traffic)
        ev_busy = evaluate_osrm_route(1, busy_osrm, [], hotspots, sunny_peak, traffic)

        self.assertGreater(ev_calm.comfort_score, ev_busy.comfort_score)
        explanation = explain_recommendation(ev_calm, [ev_calm, ev_busy], sunny_peak, traffic)
        self.assertTrue(len(explanation) > 20)


if __name__ == "__main__":
    unittest.main()
