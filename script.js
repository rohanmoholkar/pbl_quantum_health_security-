// ============================================================
// QuantumHealth — Full-Stack Frontend Logic
// ============================================================

(function () {
    'use strict';

    // ---- Scroll-triggered fade-in (IntersectionObserver) ----
    const observer = new IntersectionObserver(
        (entries) => {
            entries.forEach((e) => {
                if (e.isIntersecting) {
                    e.target.classList.add('visible');
                    observer.unobserve(e.target); // animate only once
                }
            });
        },
        { threshold: 0.12 }
    );

    document.querySelectorAll('.fade-in').forEach((el) => observer.observe(el));

    // ---- Copy-to-clipboard buttons ----
    document.querySelectorAll('.copy-btn').forEach((btn) => {
        btn.addEventListener('click', () => {
            const cmd = btn.dataset.cmd;
            navigator.clipboard.writeText(cmd).then(() => {
                btn.classList.add('copied');
                setTimeout(() => btn.classList.remove('copied'), 1500);
            });
        });
    });

    // ---- Canvas particle background ----
    const canvas = document.getElementById('particle-canvas');
    const ctx = canvas.getContext('2d');
    let W, H, particles;

    function resize() {
        W = canvas.width = window.innerWidth;
        H = canvas.height = window.innerHeight;
    }
    window.addEventListener('resize', resize);
    resize();

    class Dot {
        constructor() {
            this.x = Math.random() * W;
            this.y = Math.random() * H;
            this.vx = (Math.random() - 0.5) * 0.4;
            this.vy = (Math.random() - 0.5) * 0.4;
            this.r = Math.random() * 1.8 + 0.6;
            this.color = ['#22d3ee', '#a78bfa', '#475569'][Math.floor(Math.random() * 3)];
        }
        update() {
            this.x += this.vx;
            this.y += this.vy;
            if (this.x < 0 || this.x > W) this.vx *= -1;
            if (this.y < 0 || this.y > H) this.vy *= -1;
        }
        draw() {
            ctx.beginPath();
            ctx.arc(this.x, this.y, this.r, 0, Math.PI * 2);
            ctx.fillStyle = this.color;
            ctx.fill();
        }
    }

    function initDots() {
        const count = Math.min(Math.floor((W * H) / 18000), 120);
        particles = Array.from({ length: count }, () => new Dot());
    }

    function drawLines() {
        for (let i = 0; i < particles.length; i++) {
            for (let j = i + 1; j < particles.length; j++) {
                const dx = particles[i].x - particles[j].x;
                const dy = particles[i].y - particles[j].y;
                const dist = Math.sqrt(dx * dx + dy * dy);
                if (dist < 130) {
                    ctx.strokeStyle = `rgba(148,163,184,${(1 - dist / 130) * 0.15})`;
                    ctx.lineWidth = 0.8;
                    ctx.beginPath();
                    ctx.moveTo(particles[i].x, particles[i].y);
                    ctx.lineTo(particles[j].x, particles[j].y);
                    ctx.stroke();
                }
            }
        }
    }

    function tick() {
        requestAnimationFrame(tick);
        ctx.clearRect(0, 0, W, H);
        particles.forEach((p) => { p.update(); p.draw(); });
        drawLines();
    }

    initDots();
    tick();

    // ---- AI Demo Engine ----
    const termBody = document.getElementById('term-body');
    const analyzeBtn = document.getElementById('analyze-btn');
    const autoBtn = document.getElementById('auto-btn');
    const statTotal = document.getElementById('stat-total');
    const statAttacks = document.getElementById('stat-attacks');
    const statSafe = document.getElementById('stat-safe');
    const statConfidence = document.getElementById('stat-confidence');
    const accuracyFill = document.getElementById('accuracy-fill');
    const accuracyPct = document.getElementById('accuracy-pct');

    let sessionTotal = 0;
    let sessionAttacks = 0;
    let sessionSafe = 0;
    let sessionCorrect = 0;
    let confidenceSum = 0;

    // Severity → CSS class mapping
    const SEVERITY_CLASS = {
        safe:     'success',
        medium:   'warning',
        high:     'error',
        critical: 'danger',
        unknown:  'muted'
    };

    function addLine(text, cls, color) {
        const div = document.createElement('div');
        div.className = 'term-line ' + (cls || '');
        div.textContent = text;
        if (color) div.style.color = color;
        termBody.appendChild(div);
        termBody.scrollTop = termBody.scrollHeight;
    }

    function addConfidenceBar(confidence, color) {
        const wrap = document.createElement('div');
        wrap.className = 'term-line conf-bar-wrap';
        wrap.innerHTML = `
          <span class="conf-label">Confidence</span>
          <div class="conf-track">
            <div class="conf-fill" style="width:${confidence.toFixed(1)}%;background:${color}"></div>
          </div>
          <span class="conf-pct">${confidence.toFixed(1)}%</span>`;
        termBody.appendChild(wrap);
        termBody.scrollTop = termBody.scrollHeight;
    }

    function updateStats(data) {
        sessionTotal++;
        if (data.is_attack_prediction) sessionAttacks++;
        else sessionSafe++;
        if (data.correct_prediction) sessionCorrect++;
        confidenceSum += data.confidence;

        statTotal.textContent = sessionTotal;
        statAttacks.textContent = sessionAttacks;
        statSafe.textContent = sessionSafe;
        statConfidence.textContent = (confidenceSum / sessionTotal).toFixed(1) + '%';

        const accPct = Math.round((sessionCorrect / sessionTotal) * 100);
        accuracyFill.style.width = accPct + '%';
        accuracyPct.textContent = accPct;
    }

    async function analyzeOne() {
        const ts = new Date().toLocaleTimeString('en-GB', {hour12: false});
        addLine(`[${ts}] Intercepting network flow on Health-API :443 …`, 'muted');

        try {
            const res = await fetch('/api/analyze_traffic');
            if (!res.ok) {
                const err = await res.json().catch(() => ({}));
                throw new Error(err.message || `HTTP ${res.status}`);
            }
            const d = await res.json();

            // ── Telemetry line ────────────────────────────────────
            addLine(
                `  Flow → Dur:${d.telemetry['Flow Duration']}  ` +
                `Fwd:${d.telemetry['Total Fwd Packets']}  ` +
                `Bwd:${d.telemetry['Total Bwd Packets']}  ` +
                `Bytes/s:${d.telemetry['Flow Bytes/s']}  ` +
                `Pkts/s:${d.telemetry['Flow Packets/s']}`,
                'data'
            );

            // ── Ground-truth label ────────────────────────────────
            const icon     = d.threat_icon  || '?';
            const color    = d.threat_color || '#94a3b8';
            const severity = (d.severity    || 'unknown').toUpperCase();
            const trueLabel = d.true_label  || 'UNKNOWN';

            addLine(`  Ground Truth: ${icon} ${trueLabel}  [${severity}]`, SEVERITY_CLASS[d.severity] || 'muted', color);

            // ── Model prediction ──────────────────────────────────
            if (d.is_attack_prediction) {
                addLine(`  ✗ [BLOCKED] INTRUSION DETECTED — Source blacklisted`, 'danger');
                addLine(`    → Quantum firewall rule injected. EHR access revoked.`, 'error');
            } else {
                addLine(`  ✓ [PASSED]  Benign traffic — forwarded to health API`, 'success');
            }

            // ── Confidence bar ────────────────────────────────────
            addConfidenceBar(d.confidence, color);

            // ── Correct / incorrect ───────────────────────────────
            const verdict = d.correct_prediction
                ? '  ✔ Prediction CORRECT'
                : '  ✘ Prediction WRONG  (false ' + (d.is_attack_prediction ? 'positive' : 'negative') + ')';
            addLine(verdict, d.correct_prediction ? 'success' : 'warning');

            addLine('─'.repeat(64), 'sep');
            updateStats(d);

        } catch (err) {
            addLine('[ERROR] ' + err.message, 'danger');
            addLine('  → Is app.py running on port 5001?', 'muted');
        }
    }

    // Single analysis
    analyzeBtn.addEventListener('click', async () => {
        analyzeBtn.disabled = true;
        await analyzeOne();
        analyzeBtn.disabled = false;
    });

    // Auto-stream
    autoBtn.addEventListener('click', async () => {
        analyzeBtn.disabled = true;
        autoBtn.disabled = true;
        addLine('[AUTO] Streaming 10 consecutive flows from CICIDS2017 test set…', 'sys');
        for (let i = 0; i < 10; i++) {
            await new Promise((r) => setTimeout(r, 600));
            await analyzeOne();
        }
        addLine('[AUTO] Stream complete.', 'sys');
        analyzeBtn.disabled = false;
        autoBtn.disabled = false;
    });

})();
