document.addEventListener("DOMContentLoaded", () => {
    const socket = io();
    const bar = document.getElementById("progress-bar");
    const status = document.getElementById("status");

    socket.on("progresso", (data) => {
        bar.style.width = data.progresso + "%";
        bar.textContent = data.progresso + "%";
        status.innerHTML = "Verificando " + data.ip;
    });

    socket.on("finalizado", (data) => {
        bar.style.width = "100%";
        bar.textContent = "100%";
        status.innerHTML = "Inventário finalizado!";
    });
});
