const body = document.body;

function applyMotionGlow() {
    body.addEventListener("pointermove", (event) => {
        const x = (event.clientX / window.innerWidth - 0.5) * 14;
        const y = (event.clientY / window.innerHeight - 0.5) * 14;
        document.documentElement.style.setProperty("--mx", `${x}px`);
        document.documentElement.style.setProperty("--my", `${y}px`);
    });
}

async function refreshStatus() {
    try {
        const response = await fetch("/api/status", { cache: "no-store" });
        if (!response.ok) return;
        const status = await response.json();
        document.querySelectorAll('[data-stat="money"]').forEach((el) => (el.textContent = status.money));
        document.querySelectorAll('[data-stat="completed"]').forEach((el) => (el.textContent = status.completed));
        document.querySelectorAll('[data-stat="reputation"]').forEach((el) => (el.textContent = status.reputation));
        document.querySelectorAll('[data-stat="rank"]').forEach((el) => (el.textContent = status.rank));
        document.querySelectorAll('[data-stat="level"]').forEach((el) => (el.textContent = status.level));
        const fill = document.querySelector("[data-progress-fill]");
        if (fill) fill.style.width = `${status.progress}%`;
    } catch (_error) {
        // ignore polling errors
    }
}

function sleep(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
}

function bootTerminal() {
    const form = document.getElementById("terminal-form");
    const input = document.getElementById("terminal-input");
    const output = document.getElementById("terminal-output");
    const suggest = document.getElementById("terminal-suggest");
    const host = document.querySelector("[data-terminal-cmds]");
    if (!form || !input || !output || !host) return;

    const commands = (host.dataset.terminalCmds || "").split(",").map((c) => c.trim()).filter(Boolean);
    const historyKey = "uoc_terminal_history";
    let history = JSON.parse(localStorage.getItem(historyKey) || "[]");
    let historyIndex = history.length;

    const createLine = (text = "", cls = "") => {
        const line = document.createElement("div");
        line.className = `line ${cls}`.trim();
        line.textContent = text;
        output.appendChild(line);
        output.scrollTop = output.scrollHeight;
        return line;
    };

    const animateLine = async (text, cls = "", speed = 12) => {
        const line = createLine("", cls);
        for (const char of text) {
            line.textContent += char;
            output.scrollTop = output.scrollHeight;
            await sleep(speed);
        }
    };

    const animateProgress = async (label = "Processing") => {
        const holder = createLine(`${label}: [----------] 0%`, "warn");
        for (let i = 1; i <= 10; i += 1) {
            const pct = i * 10;
            holder.textContent = `${label}: [${"#".repeat(i)}${"-".repeat(10 - i)}] ${pct}%`;
            output.scrollTop = output.scrollHeight;
            await sleep(75);
        }
    };

    const updateSuggest = () => {
        const value = input.value.trim();
        if (!value) {
            suggest.textContent = "";
            return;
        }
        const matches = commands.filter((cmd) => cmd.startsWith(value)).slice(0, 3);
        suggest.textContent = matches.length ? `suggestion: ${matches.join("  |  ")}` : "";
    };

    input.addEventListener("input", updateSuggest);
    input.addEventListener("keydown", (event) => {
        if (event.key === "Tab") {
            event.preventDefault();
            const value = input.value.trim();
            const match = commands.find((cmd) => cmd.startsWith(value));
            if (match) {
                input.value = match;
                updateSuggest();
            }
        }
        if (event.key === "ArrowUp") {
            if (historyIndex > 0) {
                historyIndex -= 1;
                input.value = history[historyIndex] || "";
                updateSuggest();
            }
        }
        if (event.key === "ArrowDown") {
            if (historyIndex < history.length - 1) {
                historyIndex += 1;
                input.value = history[historyIndex] || "";
            } else {
                historyIndex = history.length;
                input.value = "";
            }
            updateSuggest();
        }
    });

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        const command = input.value.trim();
        if (!command) return;

        createLine(`ops@club:~$ ${command}`, "prompt-line");
        history.push(command);
        if (history.length > 150) history = history.slice(history.length - 150);
        localStorage.setItem(historyKey, JSON.stringify(history));
        historyIndex = history.length;
        input.value = "";
        updateSuggest();

        try {
            const response = await fetch("/api/terminal", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ command }),
            });
            if (!response.ok) {
                createLine("terminal error: request failed", "error");
                return;
            }

            const data = await response.json();
            if (data.effect === "clear") {
                output.innerHTML = "";
                return;
            }
            if (data.effect === "progress") {
                await animateProgress(data.progress_label || "Processing");
            }

            const cls = data.status === "error" ? "error" : data.status === "success" ? "success" : "";
            const lines = Array.isArray(data.lines) ? data.lines : [];
            for (const line of lines) {
                await animateLine(String(line), cls, data.effect === "typing" ? 9 : 5);
            }
        } catch (_error) {
            createLine("terminal error: network issue", "error");
        }
    });
}

window.addEventListener("DOMContentLoaded", () => {
    applyMotionGlow();
    refreshStatus();
    setInterval(refreshStatus, 5000);
    bootTerminal();
});