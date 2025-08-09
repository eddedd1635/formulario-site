document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('curriculo-form');
  const previewArea = document.getElementById('curriculo-preview');
  const voltarBtn = document.getElementById('voltarBtn');
  const thumbnails = document.querySelectorAll('.template-thumb');
  const hiddenInput = document.getElementById('template_escolhido');

  let templateAtual = null;

  // Atualiza preview enquanto o usuário digita
  form.querySelectorAll('input[type="text"], input[type="email"], input[type="tel"], textarea').forEach(el => {
    el.addEventListener('input', updateFields);
  });

  // Seleção de template
  thumbnails.forEach(thumb => {
    thumb.addEventListener('click', () => {
      const selectedTemplate = thumb.dataset.template; // "1","2","3"
      templateAtual = selectedTemplate;
      hiddenInput.value = `template${selectedTemplate}`; // -> template1, template2, ...
      renderTemplateFromThumb(thumb);
      updateFields();
      // mostrar botão voltar
      voltarBtn.style.display = 'inline-block';
      // esconder selector se quiser (opcional)
      // document.querySelector('.template-panel').style.display = 'none';
    });
  });

  voltarBtn.addEventListener('click', () => {
    templateAtual = null;
    hiddenInput.value = '';
    previewArea.innerHTML = '';
    voltarBtn.style.display = 'none';
    // document.querySelector('.template-panel').style.display = 'block';
  });

  function renderTemplateFromThumb(thumb) {
    const src = thumb.src; // já aponta para /static/templateX.png
    previewArea.innerHTML = `
      <div class="preview-box-inner">
        <img src="${src}" alt="Template ${thumb.dataset.template}" style="width:100%; display:block;">
        <div class="data-overlay">
          <div id="preview-nome" class="field field-nome"></div>
          <div id="preview-email" class="field field-email"></div>
          <div id="preview-contato" class="field field-contato"></div>
          <div id="preview-objetivo" class="field field-objetivo"></div>
          <div id="preview-formacao" class="field field-formacao"></div>
          <div id="preview-experiencia" class="field field-experiencia"></div>
          <div id="preview-habilidades" class="field field-habilidades"></div>
          <div id="preview-cursos" class="field field-cursos"></div>
        </div>
      </div>
    `;
  }

  function updateFields() {
    if (!templateAtual) return;
    const get = sel => form.querySelector(sel)?.value || '';

    setText('preview-nome',        get('input[placeholder="Nome"]'));
    setText('preview-email',       get('input[placeholder="Email"]'));
    setText('preview-contato',     get('input[placeholder="Contato"]'));
    setText('preview-objetivo',    get('textarea[placeholder="Objetivo Profissional"]'));
    setText('preview-formacao',    get('textarea[placeholder="Formação Acadêmica"]'));
    setText('preview-experiencia', get('textarea[placeholder="Experiência Profissional"]'));
    setText('preview-habilidades', get('textarea[placeholder="Habilidades"]'));
    setText('preview-cursos',      get('textarea[placeholder="Cursos Complementares"]'));
  }

  function setText(id, text) {
    const el = document.getElementById(id);
    if (el) el.textContent = text;
  }
});
