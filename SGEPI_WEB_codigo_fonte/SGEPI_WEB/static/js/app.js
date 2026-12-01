document.addEventListener("DOMContentLoaded", () => {
  const select = document.getElementById("epi-select");
  const feedback = document.getElementById("ca-feedback");
  if (!select || !feedback) return;
  select.addEventListener("change", async () => {
    if (!select.value) {
      feedback.textContent = "Selecione um EPI para consultar a validade cadastrada.";
      feedback.className = "field-hint";
      return;
    }
    feedback.textContent = "Consultando validade...";
    try {
      const response = await fetch(`/api/epi/${select.value}`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.erro || "Falha na consulta");
      if (data.ca_valido) {
        feedback.textContent = `CA ${data.numero_ca}: data cadastrada válida até ${data.validade_ca}. A validação final será feita ao salvar.`;
        feedback.className = "field-hint valid";
      } else {
        feedback.textContent = `ATENÇÃO: CA ${data.numero_ca} vencido ou inválido (${data.validade_ca}). A entrega será bloqueada.`;
        feedback.className = "field-hint invalid";
      }
    } catch (error) {
      feedback.textContent = "Não foi possível consultar o equipamento.";
      feedback.className = "field-hint invalid";
    }
  });
});
