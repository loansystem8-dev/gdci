(function(){
  var modal = document.getElementById('projModal');
  if (!modal) return;
  var title = document.getElementById('projTitle');
  var body = document.getElementById('projBody');
  var close = modal.querySelector('.modal-close');
  var details = {
    mt: {t:'English to Luganda MT for maternal health', b:'A two-stage system combining general-domain fine-tuning with LoRA domain adaptation on a clinically validated maternal Q&A dataset. Built so Luganda-speaking mothers in rural and semi-urban Uganda can access the lab maternal health chatbot.'},
    air: {t:'Indoor air quality monitoring system', b:'COdetect prototype for indoor carbon monoxide emission level detection and analysis for remote low-resource rural households using sensors.'},
    geo: {t:'Geospatial mapping for disaster preparedness', b:'Spatial analysis and mapping to support disaster preparedness and response planning.'},
    agri: {t:'Smart agriculture using sensor networks', b:'Data-driven agriculture leveraging sensor networks for monitoring and decision support.'},
    cancer: {t:'Breast cancer research', b:'Tumor identification and cancer recognition with kinetic analysis.'}
  };
  function open(key){
    var d = details[key];
    if (!d) return;
    title.textContent = d.t;
    body.textContent = d.b;
    modal.classList.add('open');
    document.body.style.overflow = 'hidden';
  }
  function closeModal(){
    modal.classList.remove('open');
    document.body.style.overflow = '';
  }
  document.querySelectorAll('.proj-btn').forEach(function(btn){
    btn.addEventListener('click', function(){ open(btn.getAttribute('data-project')); });
  });
  if (close) close.addEventListener('click', closeModal);
  modal.addEventListener('click', function(e){ if (e.target === modal) closeModal(); });
})();
PY