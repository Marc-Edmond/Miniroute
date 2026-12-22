// La navbar est gérée par app.js + ui.js : ce fichier ne s'occupe que du QR Code.
document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('form-qr');
  if (!form) return;

  form.addEventListener('submit', (e) => {
    e.preventDefault();

    const zoneErreurs = document.getElementById('zone-erreurs');
    const zoneSucces = document.getElementById('succes');
    const urlLongue = document.getElementById('url_longue').value.trim();

    zoneErreurs.innerHTML = '';
    zoneSucces.innerHTML = '';

    if (typeof QRCode === 'undefined') {
      zoneErreurs.textContent = "Le générateur de QR Code n'est pas disponible.";
      return;
    }

    if (!urlLongue) {
      const para = document.createElement('p');
      para.textContent = 'Le champ de création de lien ne peut être soumis vide';
      zoneErreurs.appendChild(para);
      return;
    }

    zoneSucces.innerHTML = `
      <div class="qr-container">
        <div id="qrcode-box" class="flou"></div>
        <div class="qr-actions">
          <button type="button" id="btn_pdf" class="btn btn-outline btn-telecharger">Dévoiler &amp; Télécharger PDF</button>
          <button type="button" id="btn_png" class="btn btn-outline btn-telecharger">Télécharger PNG</button>
        </div>
      </div>
    `;

    new QRCode(document.getElementById('qrcode-box'), {
      text: urlLongue,
      width: 180,
      height: 180
    });

    const qrBox = document.getElementById('qrcode-box');

    document.getElementById('btn_png').addEventListener('click', () => {
      const canvas = qrBox.querySelector('canvas');
      if (!canvas) return;
      qrBox.classList.remove('flou');
      const lien = document.createElement('a');
      lien.href = canvas.toDataURL('image/png');
      lien.download = 'miniroute-qrcode.png';
      lien.click();
    });

    document.getElementById('btn_pdf').addEventListener('click', () => {
      const canvas = qrBox.querySelector('canvas');
      if (!canvas) return;
      qrBox.classList.remove('flou');

      // jsPDF 4.x expose window.jspdf.jsPDF (pas window.jsPDF)
      const jsPDF = window.jspdf && window.jspdf.jsPDF;
      if (!jsPDF) {
        zoneErreurs.textContent = "La génération PDF n'est pas disponible.";
        return;
      }

      const doc = new jsPDF();
      doc.setFontSize(18);
      doc.text('Mon QR Code - MiniRoute', 105, 30, { align: 'center' });
      doc.addImage(canvas.toDataURL('image/png'), 'PNG', 55, 45, 100, 100);
      doc.save('miniroute-qrcode.pdf');
    });
  });
});
