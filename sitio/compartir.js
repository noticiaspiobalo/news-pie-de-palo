// Noticias Pie de Palo: botones de compartir. Archivo propio, sin nada de terceros ni rastreo.
(function () {
  var cajas = document.querySelectorAll(".compartir");
  for (var i = 0; i < cajas.length; i++) {
    (function (caja) {
      var url = caja.getAttribute("data-url"), titulo = caja.getAttribute("data-titulo");
      var nativo = caja.querySelector(".compartir-nativo");
      if (nativo && navigator.share) {
        nativo.hidden = false;
        nativo.addEventListener("click", function () {
          navigator.share({ title: titulo, text: titulo, url: url }).catch(function () {});
        });
      }
      var copiar = caja.querySelector(".compartir-copiar");
      if (copiar && navigator.clipboard) {
        copiar.hidden = false;
        copiar.addEventListener("click", function () {
          navigator.clipboard.writeText(url).then(function () {
            copiar.textContent = "¡Copiado!";
            setTimeout(function () { copiar.textContent = "Copiar enlace"; }, 2000);
          });
        });
      }
    })(cajas[i]);
  }
})();
