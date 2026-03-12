const voiceSelect = document.getElementById('voice_select');
const voiceModel = document.getElementById('voice_model');
const voiceConfig = document.getElementById('voice_config');

if (voiceSelect && voiceModel && voiceConfig) {
  const syncVoice = () => {
    const [model, config] = (voiceSelect.value || '|').split('|');
    voiceModel.value = model || '';
    voiceConfig.value = config || '';
  };
  voiceSelect.addEventListener('change', syncVoice);
  syncVoice();
}

const bindRange = (id, outId) => {
  const input = document.getElementById(id);
  const out = document.getElementById(outId);
  if (!input || !out) return;
  const sync = () => out.textContent = input.value;
  input.addEventListener('input', sync);
  sync();
};

bindRange('length_scale', 'length_value');
bindRange('noise_scale', 'noise_value');
bindRange('noise_w', 'noisew_value');
