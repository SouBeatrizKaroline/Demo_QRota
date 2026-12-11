"""Testes unitarios do motor de roteamento quantico sensorial QRota."""

from __future__ import annotations

import unittest

from src.graph_qubo import SensoryWeights, get_urban_commute_routes
from src.qaoa_router import optimize_calm_route


class TestQRota(unittest.TestCase):
    def test_qaoa_selects_calmest_urban_route(self) -> None:
        routes = get_urban_commute_routes()
        result = optimize_calm_route(routes, SensoryWeights(), layers=2)
        self.assertEqual(result.selected_route_id, "R3")
        self.assertEqual(result.best_bitstring.count("1"), 1)
        self.assertGreater(result.sensory_reduction_pct, 60.0)
        self.assertIn("OPENQASM 3.0;", result.openqasm3)


if __name__ == "__main__":
    unittest.main()
