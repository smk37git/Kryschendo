// Intuitive Workshop page: poster lightbox + private-session field toggle
document.addEventListener('DOMContentLoaded', () => {
  const dialog = document.getElementById('poster-dialog');
  if (dialog && typeof dialog.showModal === 'function') {
    const dialogImg = dialog.querySelector('img');
    let opener = null;

    document.querySelectorAll('[data-poster-zoom]').forEach((link) => {
      link.addEventListener('click', (event) => {
        event.preventDefault();
        const thumb = link.querySelector('img');
        opener = link;
        dialogImg.src = link.href;
        dialogImg.alt = thumb ? thumb.alt : '';
        dialog.showModal();
      });
    });

    const close = () => dialog.close();
    dialog.querySelector('[data-poster-close]').addEventListener('click', close);
    // Clicking the backdrop (outside the image) closes the poster
    dialog.addEventListener('click', (event) => {
      if (event.target === dialog) close();
    });
    dialogImg.addEventListener('click', close);
    dialog.addEventListener('close', () => {
      if (opener) opener.focus();
    });
  }

  const form = document.getElementById('workshop-form');
  if (!form) return;

  const select = form.querySelector('select[name="workshop"]');
  const privateFields = document.getElementById('private-fields');
  const privateIds = (form.dataset.privateIds || '').split(',').filter(Boolean);

  const syncPrivateFields = () => {
    const isPrivate = privateIds.includes(select.value);
    privateFields.hidden = !isPrivate;
    privateFields.querySelector('select').required = isPrivate;
  };

  select.addEventListener('change', syncPrivateFields);
  syncPrivateFields();
});
