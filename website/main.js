// =====================================================================
// ZENITH AI — Landing Page Interactive Engine
// =====================================================================

document.addEventListener("DOMContentLoaded", () => {
  const terminalScreen = document.getElementById("sim-terminal-screen");
  const statusMode = document.getElementById("sim-status-mode");
  const chips = document.querySelectorAll(".cmd-chip");

  const SIMULATION_SCRIPTS = {
    auth: [
      { type: "user", text: 'You: "Who am I?"' },
      { type: "system", text: "[VISION] Capturing 10 frames from webcam stream (640x480)..." },
      { type: "system", text: "[LIVENESS] Checking head position variance: x_var=4.2 > 2.0 (Live human confirmed)." },
      { type: "system", text: "[LBPH] Face recognized: User (Confidence: 84% > threshold 65%)." },
      { type: "jarvis", text: '[Jarvis] "Welcome back, User. Biometric authentication confirmed."' }
    ],
    vscode: [
      { type: "user", text: 'You: "Open VS Code and play lo-fi music"' },
      { type: "system", text: '[ROUTER] Intent classified: MULTI_TASK (open_app + play_media)' },
      { type: "system", text: '[APP_RESOLVER] Resolved "code.exe" via PATH -> Spawning process PID 12840' },
      { type: "system", text: '[MEDIA] Dispatching search to YouTube: "lo-fi beats"' },
      { type: "jarvis", text: '[Jarvis] "Launching Visual Studio Code and tuning in to lo-fi radio."' }
    ],
    system: [
      { type: "user", text: 'You: "Take screenshot and mute volume"' },
      { type: "system", text: '[SYSTEM] PyAutoGUI grabbing display capture: saved to %USERPROFILE%\\Pictures\\Screenshots' },
      { type: "system", text: '[WIN32] pywin32 toggling master mute state (0xAD VK_VOLUME_MUTE)' },
      { type: "jarvis", text: '[Jarvis] "Screenshot captured and system audio muted."' }
    ],
    ai: [
      { type: "user", text: 'You: "What is quantum entanglement?"' },
      { type: "system", text: '[GROQ] Invoking Llama-3.3-70b-versatile via REST endpoint...' },
      { type: "system", text: '[GROQ] Latency: 284ms. 142 tokens received.' },
      { type: "jarvis", text: '[Jarvis] "Quantum entanglement is a phenomenon where pairs of particles become interconnected such that the state of one instantaneously determines the state of the other, regardless of distance."' }
    ],
    offline: [
      { type: "user", text: 'You: "What time is it in Tokyo?"' },
      { type: "system", text: '[NETWORK] Cloud API unreachable (simulated disconnect).' },
      { type: "system", text: '[FALLBACK] Engaging offline world clock & knowledge dictionary.' },
      { type: "jarvis", text: '[Jarvis] "Tokyo is currently at UTC+9. Local calculations show 4:32 AM."' }
    ]
  };

  let isTyping = false;

  chips.forEach(chip => {
    chip.addEventListener("click", () => {
      if (isTyping) return;

      chips.forEach(c => c.classList.remove("active"));
      chip.classList.add("active");

      const cmdKey = chip.getAttribute("data-cmd");
      const steps = SIMULATION_SCRIPTS[cmdKey];
      if (!steps) return;

      runSimulation(steps);
    });
  });

  function runSimulation(steps) {
    isTyping = true;
    statusMode.textContent = "SYSTEM: PROCESSING";
    statusMode.style.color = "#00e5ff";
    statusMode.style.background = "rgba(0, 229, 255, 0.1)";

    terminalScreen.innerHTML = "";

    let stepIndex = 0;

    function nextStep() {
      if (stepIndex >= steps.length) {
        isTyping = false;
        statusMode.textContent = "SYSTEM: READY";
        statusMode.style.color = "#10b981";
        statusMode.style.background = "rgba(16, 185, 129, 0.1)";
        return;
      }

      const item = steps[stepIndex];
      const line = document.createElement("div");
      line.className = `terminal-line ${item.type}-line`;
      line.textContent = item.text;
      terminalScreen.appendChild(line);
      terminalScreen.scrollTop = terminalScreen.scrollHeight;

      stepIndex++;
      const delay = item.type === "user" ? 300 : item.type === "system" ? 450 : 650;
      setTimeout(nextStep, delay);
    }

    nextStep();
  }
});
