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


    def test_city_presets_and_live_sensory_checkins_ttl(self):
        import tempfile
        from datetime import datetime, timedelta, timezone
        from pathlib import Path
        from src.city_presets import (
            detect_nearest_city,
            get_city_suggestions,
            record_sensory_checkin,
            summarize_place_checkins,
        )
        from src.app_styles import build_app_css

        self.assertEqual(detect_nearest_city((-8.04, -34.90)), "Recife")
        rec_sugg = get_city_suggestions(city_filter="Recife")
        self.assertTrue(any(s["kind"] == "ajuda" for s in rec_sugg))
        self.assertTrue(any(s["kind"] == "sobrecarga" for s in rec_sugg))

        with tempfile.TemporaryDirectory() as tmpdir:
            store = Path(tmpdir) / "checkins.json"
            now = datetime(2026, 12, 11, 18, 0, tzinfo=timezone.utc)
            # Relato antigo (> 3h) deve expirar
            record_sensory_checkin(
                place_id="rec-jaqueira",
                place_name="Parque da Jaqueira",
                crowd="cheio",
                noise="barulhento",
                temp="quente",
                storage_path=store,
                now=now - timedelta(hours=5),
            )
            self.assertIsNone(summarize_place_checkins("rec-jaqueira", storage_path=store, now=now))

            # Relato recente (15 min atrás) deve aparecer ativo
            record_sensory_checkin(
                place_id="rec-jaqueira",
                place_name="Parque da Jaqueira",
                crowd="tranquilo",
                noise="silencioso",
                temp="agradavel",
                light="suave",
                storage_path=store,
                now=now - timedelta(minutes=15),
            )
            summary = summarize_place_checkins("rec-jaqueira", storage_path=store, now=now)
            self.assertIsNotNone(summary)
            self.assertEqual(summary["status_tone"], "calmo")
            self.assertIn("há 15 min", summary["freshness"])
            self.assertGreater(summary["comfort_delta"], 0)

        # Verifica token on_accent no modo escuro para garantir contraste acessível
        dark_palette = {
            "bg": "#0F171C", "bg_grad": "none", "sidebar_bg": "#141F25",
            "surface": "#18242B", "surface_soft": "#203039", "border": "#2B3F4A",
            "text": "#ECF3F2", "muted": "#9BB1B7", "accent": "#4FD1C5",
            "accent_2": "#38B2AC", "accent_soft": "#163536", "warn": "#E5A54B",
            "warn_soft": "#322717", "good": "#5CD696", "good_soft": "#163526",
            "shadow": "none", "shadow_sm": "none", "is_dark": True, "on_accent": "#0B1F1E",
        }
        css = build_app_css(dark_palette, "16px", "16px", False, "none")
        self.assertIn("color: #0B1F1E !important;", css)



    def test_keyless_map_tiles_no_carto(self) -> None:
        from pathlib import Path
        content = Path("src/app_helpers.py").read_text(encoding="utf-8")
        self.assertNotIn("cartocdn.com", content)
        self.assertIn("arcgisonline.com", content)
        self.assertIn("tile.openstreetmap.org", content)

    def test_sensory_ml_and_open_apis(self) -> None:
        from types import SimpleNamespace
        from src.graph_qubo import CandidateRoute, UrbanSegment
        from src.open_apis_br import HolidayContext, parse_brazil_cep
        from src.sensory_ml import (
            SensoryMLPredictor,
            adapt_user_weights,
            build_ai_route_insight,
            cluster_sensory_zones,
        )

        self.assertEqual(parse_brazil_cep("50030-230"), "50030230")
        self.assertIsNone(parse_brazil_cep("Parque da Jaqueira"))

        seg_calm = UrbanSegment("S1", "A", "B", 800, 48.0, 0.20, 0.25, True)
        seg_loud = UrbanSegment("S2", "A", "B", 800, 82.0, 0.85, 0.78, False)
        ev_calm = SimpleNamespace(
            candidate=CandidateRoute("R1", "Calma", [seg_calm]),
            major_road_pct=15,
            nearby_refuges=4,
            nearby_hotspots=1,
            personal_overloads=(),
            personal_helps=("Parque",),
        )
        ev_loud = SimpleNamespace(
            candidate=CandidateRoute("R2", "Agitada", [seg_loud]),
            major_road_pct=85,
            nearby_refuges=0,
            nearby_hotspots=9,
            personal_overloads=("Terminal",),
            personal_helps=(),
        )

        ml = SensoryMLPredictor()
        used = ml.adapt_online(
            marked_places=[{"kind": "sobrecarga", "reasons": ["Barulho alto", "Multidão"]}],
            live_checkins={"p1": {"status_tone": "calmo"}},
        )
        self.assertEqual(used, 2)
        pred_calm = ml.predict_route(ev_calm, holiday_ctx=HolidayContext(False, "", "", 0.0))
        pred_loud = ml.predict_route(ev_loud, holiday_ctx=HolidayContext(False, "", "", 0.0))
        self.assertGreater(pred_calm.predicted_comfort, pred_loud.predicted_comfort)
        self.assertLess(pred_calm.overload_risk_pct, pred_loud.overload_risk_pct)

        zones = cluster_sensory_zones(
            refuges=[{"lat": -8.03, "lon": -34.90}, {"lat": -8.031, "lon": -34.901}],
            hotspots=[{"lat": -8.06, "lon": -34.87}, {"lat": -8.061, "lon": -34.872}],
        )
        self.assertGreaterEqual(len(zones), 2)

        bonuses, hint = adapt_user_weights([{"kind": "sobrecarga", "reasons": ["Barulho alto"]}])
        self.assertEqual(bonuses["noise"], 1)
        self.assertIn("ruído", hint)

        insight = build_ai_route_insight(ev_calm, pred_calm, adapted_hint=hint, zones=zones)
        self.assertTrue(insight.headline)
        self.assertIn("bolsão", insight.zones_summary)


if __name__ == "__main__":
    unittest.main()
