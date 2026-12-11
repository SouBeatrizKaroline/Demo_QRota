"""Componentes interativos HTML/CSS/JS do QRota (Céu Vivo e Estúdio de Respiração com o Nino)."""

from __future__ import annotations

import html
from typing import Any, Dict

from .sensory_atmosphere import CloudMascotState, render_cloud_mascot_svg


def _interactive_sky_canvas_html(
    cloud: CloudMascotState,
    drops: int,
    level_name: str,
    palette: Dict[str, Any],
    calm_still: bool = False,
) -> str:
    """Céu interativo do usuário com o Nino vivo + mini-jogo calmo de tocar gotinhas."""
    nino_svg = render_cloud_mascot_svg(cloud, size=104, show_aura=False, animated=not calm_still)
    has_leaves = drops >= 20
    has_stars = drops >= 45
    has_rainbow = drops >= 80
    has_fireflies = drops >= 120
    sky_top = "#132630" if palette["is_dark"] else ("#DDEEE8" if drops < 45 else ("#D6E8F2" if drops < 80 else "#DFECF6"))
    sky_bot = "#1B343A" if palette["is_dark"] else "#FAF8F5"
    accent = palette["accent"]
    text = palette["text"]
    muted = palette["muted"]
    pill_bg = "rgba(24, 36, 43, 0.88)" if palette["is_dark"] else "rgba(255, 255, 255, 0.90)"
    pill_fg = palette["text"] if palette["is_dark"] else "#1E2B25"
    footer_bg = "rgba(24, 36, 43, 0.84)" if palette["is_dark"] else "rgba(255, 255, 255, 0.82)"
    still_js = "true" if calm_still else "false"
    return f"""
    <!DOCTYPE html>
    <html lang="pt-BR">
    <head>
      <meta charset="utf-8" />
      <style>
        @import url('https://fonts.googleapis.com/css2?family=Lexend:wght@400;500;600;700;800&display=swap');
        * {{ box-sizing: border-box; }}
        html, body {{
          margin: 0; padding: 0; background: transparent;
          font-family: "Lexend", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
          color: {text};
        }}
        .sky-box {{
          position: relative;
          width: 100%;
          height: 315px;
          border-radius: 24px;
          overflow: hidden;
          border: 1.5px solid {palette["border"]};
          background: linear-gradient(180deg, {sky_top} 0%, {sky_bot} 100%);
          user-select: none;
          -webkit-tap-highlight-color: transparent;
        }}
        .sky-hud {{
          position: absolute;
          top: 12px; left: 14px; right: 14px;
          z-index: 6;
          display: flex;
          justify-content: space-between;
          align-items: center;
          flex-wrap: wrap;
          gap: 8px;
          pointer-events: none;
        }}
        .sky-pill {{
          background: {pill_bg};
          color: {pill_fg};
          border: 1px solid {palette["border"]};
          border-radius: 999px;
          padding: 5px 12px;
          font-size: 12.5px;
          font-weight: 700;
          backdrop-filter: blur(6px);
        }}
        .sky-nino {{
          position: absolute;
          left: 50%;
          top: 52%;
          transform: translate(-50%, -50%);
          z-index: 4;
          cursor: pointer;
          transition: transform 0.25s ease;
          animation: {"none" if calm_still else "skyFloat 5s ease-in-out infinite"};
        }}
        .sky-nino:active {{ transform: translate(-50%, -50%) scale(1.1); }}
        @keyframes skyFloat {{
          0%, 100% {{ transform: translate(-50%, -50%) translateY(0px); }}
          50% {{ transform: translate(-50%, -50%) translateY(-9px); }}
        }}
        .sky-rainbow {{
          position: absolute;
          left: 50%; bottom: -85px;
          transform: translateX(-50%);
          width: 440px; height: 220px;
          border-radius: 440px 440px 0 0;
          border: 18px solid rgba(130, 179, 153, 0.28);
          box-shadow: 0 0 0 14px rgba(217, 140, 64, 0.16), 0 0 0 28px rgba(154, 188, 224, 0.16);
          pointer-events: none;
          z-index: 1;
        }}
        .star {{
          position: absolute;
          color: #D9A441;
          font-size: 14px;
          opacity: 0.72;
          pointer-events: none;
          animation: {"none" if calm_still else "twinkle 3.8s ease-in-out infinite"};
        }}
        @keyframes twinkle {{
          0%, 100% {{ opacity: 0.35; transform: scale(0.9); }}
          50% {{ opacity: 0.95; transform: scale(1.15); }}
        }}
        .drop-orb {{
          position: absolute;
          z-index: 5;
          width: 42px;
          height: 42px;
          border-radius: 50%;
          background: radial-gradient(circle at 35% 30%, #FFFFFF 0%, #BFE3D5 55%, rgba(26,94,78,0.35) 100%);
          border: 1.5px solid rgba(26,94,78,0.45);
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 17px;
          cursor: pointer;
          box-shadow: 0 6px 16px rgba(26,94,78,0.16);
          transition: transform 0.18s ease, opacity 0.25s ease;
        }}
        .drop-orb:hover {{ transform: scale(1.14); }}
        .pop-txt {{
          position: absolute;
          z-index: 7;
          font-weight: 800;
          font-size: 13px;
          color: {accent};
          pointer-events: none;
          animation: popFloat 0.9s ease-out forwards;
        }}
        @keyframes popFloat {{
          0% {{ opacity: 1; transform: translateY(0) scale(0.95); }}
          100% {{ opacity: 0; transform: translateY(-34px) scale(1.15); }}
        }}
        .sky-footer {{
          position: absolute;
          bottom: 10px; left: 14px; right: 14px;
          z-index: 6;
          text-align: center;
          font-size: 12.5px;
          font-weight: 600;
          color: {pill_fg};
          background: {footer_bg};
          border-radius: 999px;
          padding: 5px 12px;
          backdrop-filter: blur(4px);
        }}
      </style>
    </head>
    <body>
      <div id="sky" class="sky-box">
        <div class="sky-hud">
          <span class="sky-pill">☁️ {html.escape(level_name)} • 💧 {drops} gotinhas</span>
          <span id="caughtPill" class="sky-pill">✨ Tocadas agora: 0</span>
        </div>

        {'<div class="sky-rainbow"></div>' if has_rainbow else ''}
        {'<span class="star" style="left:12%;top:26%;">✦</span><span class="star" style="left:82%;top:24%;animation-delay:1.1s;">✦</span><span class="star" style="left:26%;top:18%;animation-delay:2s;">✧</span><span class="star" style="left:72%;top:36%;animation-delay:0.6s;">✦</span>' if has_stars else ''}
        {'<span class="star" style="left:18%;top:62%;color:#5FA387;">🍃</span><span class="star" style="left:78%;top:58%;color:#5FA387;animation-delay:1.4s;">🍃</span>' if has_leaves else ''}
        {'<span class="star" style="left:36%;top:68%;color:#E5B85C;">✨</span><span class="star" style="left:64%;top:22%;color:#E5B85C;animation-delay:1.8s;">✨</span>' if has_fireflies else ''}

        <div id="skyNino" class="sky-nino" title="Toque no Nino">{nino_svg}</div>
        <div id="skyFooter" class="sky-footer">Toque nas gotinhas flutuantes ou no Nino para interagir sem pressa ☁️</div>
      </div>
      <script>
        const sky = document.getElementById('sky');
        const skyNino = document.getElementById('skyNino');
        const caughtPill = document.getElementById('caughtPill');
        const skyFooter = document.getElementById('skyFooter');
        const still = {still_js};
        let caught = 0;

        const ninoLines = [
          'Oi! Seu céu está ficando cada vez mais sereno ☁️',
          'Toque nas gotinhas quando quiser relaxar um pouquinho 💧',
          'Lembre-se: você pode salvar ou apagar seu Céu quando quiser 🌿',
          'Estou cuidando do seu ritmo por aqui 💚'
        ];
        let lineIdx = 0;

        function showPop(x, y, label) {{
          const el = document.createElement('div');
          el.className = 'pop-txt';
          el.textContent = label;
          el.style.left = x + 'px';
          el.style.top = y + 'px';
          sky.appendChild(el);
          setTimeout(() => el.remove(), 920);
        }}

        skyNino.addEventListener('click', (ev) => {{
          const rect = sky.getBoundingClientRect();
          showPop(ev.clientX - rect.left - 12, ev.clientY - rect.top - 16, '💚');
          skyFooter.textContent = ninoLines[lineIdx % ninoLines.length];
          lineIdx += 1;
        }});

        function spawnOrb() {{
          if (sky.querySelectorAll('.drop-orb').length >= 4) return;
          const orb = document.createElement('div');
          orb.className = 'drop-orb';
          orb.textContent = Math.random() > 0.35 ? '💧' : '🌿';
          const w = sky.clientWidth || 500;
          const leftPct = 10 + Math.random() * 78;
          const topPct = 24 + Math.random() * 48;
          orb.style.left = leftPct + '%';
          orb.style.top = topPct + '%';
          orb.addEventListener('click', (ev) => {{
            ev.stopPropagation();
            caught += 1;
            caughtPill.textContent = '✨ Tocadas agora: ' + caught;
            const rect = sky.getBoundingClientRect();
            showPop(ev.clientX - rect.left - 14, ev.clientY - rect.top - 14, '+1 calma ✨');
            orb.style.opacity = '0';
            orb.style.transform = 'scale(1.4)';
            setTimeout(() => orb.remove(), 220);
            setTimeout(spawnOrb, 900);
          }});
          sky.appendChild(orb);
        }}

        for (let i = 0; i < 3; i++) {{
          setTimeout(spawnOrb, i * 450);
        }}
      </script>
    </body>
    </html>
    """


def _interactive_pause_studio_html(
    cloud: CloudMascotState,
    palette: Dict[str, Any],
    calm_still: bool = False,
) -> str:
    """Estúdio interativo de respiração guiada com o Nino (tempo real, ritmos, toque e som opcional)."""
    nino_svg = render_cloud_mascot_svg(cloud, size=146, show_aura=False, animated=False)
    accent = palette["accent"]
    on_accent = palette.get("on_accent", "#0B1F1E" if palette.get("is_dark") else "#FFFFFF")
    euc = palette.get("eucalyptus", palette["accent_2"])
    surface = palette["surface"]
    surface_soft = palette["surface_soft"]
    border = palette["border"]
    text = palette["text"]
    muted = palette["muted"]
    accent_soft = palette["accent_soft"]
    still_js = "true" if calm_still else "false"
    return f"""
    <!DOCTYPE html>
    <html lang="pt-BR">
    <head>
      <meta charset="utf-8" />
      <style>
        @import url('https://fonts.googleapis.com/css2?family=Lexend:wght@400;500;600;700;800&display=swap');
        * {{ box-sizing: border-box; }}
        html, body {{
          margin: 0;
          padding: 0;
          background: transparent;
          font-family: "Lexend", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
          color: {text};
        }}
        .studio {{
          background: {surface};
          border: 1.5px solid {border};
          border-radius: 26px;
          padding: 22px 22px 20px 22px;
          text-align: center;
          box-shadow: 0 10px 28px rgba(30, 43, 37, 0.06);
        }}
        .kicker {{
          font-size: 13px;
          font-weight: 700;
          color: {accent};
          letter-spacing: 0.03em;
          text-transform: uppercase;
        }}
        .sub {{
          font-size: 13px;
          color: {muted};
          margin-top: 3px;
        }}
        .rhythm-row {{
          display: flex;
          justify-content: center;
          flex-wrap: wrap;
          gap: 8px;
          margin: 14px 0 8px 0;
        }}
        .rhythm-btn {{
          cursor: pointer;
          border: 1.5px solid {border};
          background: {surface_soft};
          color: {text};
          border-radius: 999px;
          padding: 6px 13px;
          font-family: inherit;
          font-size: 12.5px;
          font-weight: 600;
          transition: all 0.18s ease;
        }}
        .rhythm-btn:hover {{
          border-color: {accent};
        }}
        .rhythm-btn.active {{
          background: {accent};
          color: {on_accent};
          border-color: {accent};
        }}
        .stage {{
          position: relative;
          width: 210px;
          height: 205px;
          margin: 8px auto 6px auto;
          display: flex;
          align-items: center;
          justify-content: center;
          cursor: pointer;
          user-select: none;
          -webkit-tap-highlight-color: transparent;
        }}
        .ripple {{
          position: absolute;
          border-radius: 50%;
          border: 2px solid {euc};
          background: radial-gradient(circle, {accent_soft} 0%, transparent 72%);
          width: 158px;
          height: 158px;
          opacity: 0.55;
          transition: transform 0.9s cubic-bezier(0.37, 0, 0.63, 1), opacity 0.9s ease;
        }}
        .ripple-2 {{
          position: absolute;
          border-radius: 50%;
          border: 1.5px dashed {euc};
          width: 192px;
          height: 192px;
          opacity: 0.35;
          transition: transform 1.1s cubic-bezier(0.37, 0, 0.63, 1), opacity 1.1s ease;
        }}
        .nino-wrap {{
          position: relative;
          z-index: 2;
          display: flex;
          align-items: center;
          justify-content: center;
          transition: transform 0.9s cubic-bezier(0.37, 0, 0.63, 1);
        }}
        .stage.inhale .nino-wrap {{ transform: scale(1.13) translateY(-4px); }}
        .stage.inhale .ripple {{ transform: scale(1.22); opacity: 0.85; }}
        .stage.inhale .ripple-2 {{ transform: scale(1.14); opacity: 0.55; }}
        .stage.hold .nino-wrap {{ transform: scale(1.15) translateY(-6px); }}
        .stage.hold .ripple {{ transform: scale(1.26); opacity: 0.95; }}
        .stage.hold .ripple-2 {{ transform: scale(1.18); opacity: 0.65; }}
        .stage.exhale .nino-wrap {{ transform: scale(0.94) translateY(2px); }}
        .stage.exhale .ripple {{ transform: scale(0.92); opacity: 0.4; }}
        .stage.exhale .ripple-2 {{ transform: scale(0.95); opacity: 0.25; }}
        .stage.still .nino-wrap, .stage.still .ripple, .stage.still .ripple-2 {{
          transform: none !important;
        }}
        .spark {{
          position: absolute;
          z-index: 5;
          pointer-events: none;
          font-size: 16px;
          animation: sparkUp 1.1s ease-out forwards;
        }}
        @keyframes sparkUp {{
          0% {{ opacity: 1; transform: translate(0, 0) scale(0.8); }}
          100% {{ opacity: 0; transform: translate(var(--dx), -48px) scale(1.25); }}
        }}
        .phase-title {{
          font-size: 23px;
          font-weight: 800;
          color: {text};
          margin: 4px 0 2px 0;
        }}
        .phase-count {{
          font-size: 15px;
          font-weight: 700;
          color: {accent};
          min-height: 22px;
        }}
        .bar-track {{
          height: 11px;
          border-radius: 999px;
          background: {surface_soft};
          overflow: hidden;
          max-width: 360px;
          margin: 12px auto 8px auto;
        }}
        .bar-fill {{
          height: 100%;
          width: 0%;
          border-radius: 999px;
          background: linear-gradient(90deg, {accent} 0%, {euc} 100%);
          transition: width 0.12s linear;
        }}
        .nino-msg {{
          font-size: 13px;
          color: {muted};
          min-height: 20px;
          margin-bottom: 12px;
        }}
        .ctrl-row {{
          display: flex;
          justify-content: center;
          flex-wrap: wrap;
          gap: 8px;
          align-items: center;
        }}
        .ctrl-btn {{
          cursor: pointer;
          border: 1.5px solid {border};
          background: {surface};
          color: {text};
          border-radius: 12px;
          padding: 7px 14px;
          font-family: inherit;
          font-size: 12.5px;
          font-weight: 700;
          transition: all 0.16s ease;
        }}
        .ctrl-btn:hover {{
          border-color: {accent};
          background: {accent_soft};
        }}
        .ctrl-btn.on {{
          border-color: {accent};
          background: {accent_soft};
          color: {accent};
        }}
        .cycles-pill {{
          font-size: 12.5px;
          font-weight: 700;
          padding: 6px 12px;
          border-radius: 999px;
          background: {accent_soft};
          color: {accent};
        }}
      </style>
    </head>
    <body>
      <div class="studio">
        <div class="kicker">Modo Pausa • Respire com o Nino</div>
        <div class="sub">Toque no Nino para interagir • escolha o ritmo mais confortável para você</div>

        <div class="rhythm-row">
          <button class="rhythm-btn active" data-r="4,4,4">Calma 4-4-4</button>
          <button class="rhythm-btn" data-r="4,7,8">Relaxar 4-7-8</button>
          <button class="rhythm-btn" data-r="3,3,3">Suave 3-3-3</button>
        </div>

        <div id="stage" class="stage inhale" title="Toque no Nino para um carinho">
          <div class="ripple-2"></div>
          <div class="ripple"></div>
          <div class="nino-wrap">{nino_svg}</div>
        </div>

        <div id="phaseTitle" class="phase-title">Inspire devagar...</div>
        <div id="phaseCount" class="phase-count">4 segundos</div>
        <div class="bar-track"><div id="barFill" class="bar-fill"></div></div>
        <div id="ninoMsg" class="nino-msg">Tudo bem desacelerar. Você pode retomar quando se sentir confortável.</div>

        <div class="ctrl-row">
          <button id="toggleRun" class="ctrl-btn">⏸️ Pausar ritmo</button>
          <button id="toggleSound" class="ctrl-btn">🔇 Som suave: Desligado</button>
          <span id="cyclesPill" class="cycles-pill">☁️ Ciclos: 0</span>
        </div>
      </div>

      <script>
        const stillMode = {still_js};
        const stage = document.getElementById('stage');
        const phaseTitle = document.getElementById('phaseTitle');
        const phaseCount = document.getElementById('phaseCount');
        const barFill = document.getElementById('barFill');
        const ninoMsg = document.getElementById('ninoMsg');
        const toggleRun = document.getElementById('toggleRun');
        const toggleSound = document.getElementById('toggleSound');
        const cyclesPill = document.getElementById('cyclesPill');

        if (stillMode) stage.classList.add('still');

        let durations = [4, 4, 4];
        const phaseMeta = [
          {{ cls: 'inhale', title: 'Inspire devagar...', freq: 396 }},
          {{ cls: 'hold',   title: 'Segure suavemente...', freq: 440 }},
          {{ cls: 'exhale', title: 'Solte o ar bem devagar...', freq: 330 }}
        ];

        let running = true;
        let soundOn = false;
        let phaseIdx = 0;
        let phaseElapsed = 0;
        let cycles = 0;
        let lastTick = performance.now();
        let audioCtx = null;

        function playGentleTone(freq) {{
          if (!soundOn) return;
          try {{
            if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = audioCtx.createOscillator();
            const gain = audioCtx.createGain();
            osc.type = 'sine';
            osc.frequency.value = freq;
            gain.gain.setValueAtTime(0.0001, audioCtx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.045, audioCtx.currentTime + 0.15);
            gain.gain.exponentialRampToValueAtTime(0.0001, audioCtx.currentTime + 1.1);
            osc.connect(gain);
            gain.connect(audioCtx.destination);
            osc.start();
            osc.stop(audioCtx.currentTime + 1.15);
          }} catch (e) {{}}
        }}

        function applyPhase() {{
          const m = phaseMeta[phaseIdx];
          stage.classList.remove('inhale', 'hold', 'exhale');
          stage.classList.add(m.cls);
          phaseTitle.textContent = m.title;
          playGentleTone(m.freq);
        }}

        function tick(now) {{
          const dt = Math.min(0.25, (now - lastTick) / 1000);
          lastTick = now;
          if (running) {{
            phaseElapsed += dt;
            const dur = durations[phaseIdx];
            if (phaseElapsed >= dur) {{
              phaseElapsed = 0;
              phaseIdx = (phaseIdx + 1) % 3;
              if (phaseIdx === 0) {{
                cycles += 1;
                cyclesPill.textContent = '☁️ Ciclos: ' + cycles;
              }}
              applyPhase();
            }}
            const curDur = durations[phaseIdx];
            const rem = Math.max(1, Math.ceil(curDur - phaseElapsed));
            phaseCount.textContent = rem + (rem === 1 ? ' segundo' : ' segundos');
            const totalCycle = durations[0] + durations[1] + durations[2];
            const elapsedBefore = phaseIdx === 0 ? 0 : (phaseIdx === 1 ? durations[0] : durations[0] + durations[1]);
            const pct = Math.min(100, ((elapsedBefore + phaseElapsed) / totalCycle) * 100);
            barFill.style.width = pct.toFixed(1) + '%';
          }}
          requestAnimationFrame(tick);
        }}

        document.querySelectorAll('.rhythm-btn').forEach(btn => {{
          btn.addEventListener('click', () => {{
            document.querySelectorAll('.rhythm-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            durations = btn.dataset.r.split(',').map(Number);
            phaseIdx = 0;
            phaseElapsed = 0;
            applyPhase();
          }});
        }});

        toggleRun.addEventListener('click', () => {{
          running = !running;
          lastTick = performance.now();
          toggleRun.textContent = running ? '⏸️ Pausar ritmo' : '▶️ Retomar ritmo';
        }});

        toggleSound.addEventListener('click', () => {{
          soundOn = !soundOn;
          toggleSound.classList.toggle('on', soundOn);
          toggleSound.textContent = soundOn ? '🔊 Som suave: Ligado' : '🔇 Som suave: Desligado';
          if (soundOn) playGentleTone(396);
        }});

        const cheers = [
          'Você está indo muito bem 🌿',
          'Sem pressa, seu tempo importa ☁️',
          'Cada respiração deixa o caminho mais leve 💚',
          'Estou aqui com você, respire tranquilo ✨'
        ];
        let cheerIdx = 0;
        stage.addEventListener('click', () => {{
          ninoMsg.textContent = cheers[cheerIdx % cheers.length];
          cheerIdx += 1;
          if (!stillMode) {{
            const icons = ['🌿', '✨', '☁️'];
            icons.forEach((ic, idx) => {{
              const sp = document.createElement('span');
              sp.className = 'spark';
              sp.textContent = ic;
              sp.style.left = (85 + (idx - 1) * 34) + 'px';
              sp.style.top = '72px';
              sp.style.setProperty('--dx', ((idx - 1) * 26) + 'px');
              stage.appendChild(sp);
              setTimeout(() => sp.remove(), 1150);
            }});
          }}
        }});

        applyPhase();
        requestAnimationFrame(tick);
      </script>
    </body>
    </html>
    """
