// Noticias Pie de Palo: hora de Argentina en vivo. Archivo propio, no se conecta con nadie.
(function () {
  var el = document.getElementById("reloj");
  if (!el || !window.Intl) return;
  var f;
  try {
    f = new Intl.DateTimeFormat("es-AR", {hour: "2-digit", minute: "2-digit", hour12: false,
                                         timeZone: "America/Argentina/Buenos_Aires"});
  } catch (e) { return; }
  function poner() { el.textContent = f.format(new Date()); }
  poner();
  setInterval(poner, 10000);
})();

// Fiestas: muestra cada franja solo en su ventana, con la fecha de Argentina.
(function () {
  var franjas = document.querySelectorAll(".fiesta[data-desde]");
  if (!franjas.length || !window.Intl) return;
  var f;
  try {
    f = new Intl.DateTimeFormat("en-CA", {year: "numeric", month: "2-digit", day: "2-digit",
                                         timeZone: "America/Argentina/Buenos_Aires"});
  } catch (e) { return; }
  function revisar() {
    var hoy = f.format(new Date());
    for (var i = 0; i < franjas.length; i++) {
      var d = franjas[i].getAttribute("data-desde"), h = franjas[i].getAttribute("data-hasta");
      franjas[i].hidden = !(hoy >= d && hoy < h);
    }
  }
  revisar();
  setInterval(revisar, 60000);
})();
