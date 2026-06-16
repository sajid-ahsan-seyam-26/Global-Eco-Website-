(function(){
  const navToggle = document.querySelector('[data-nav-toggle]');
  const nav = document.querySelector('[data-nav]');
  if(navToggle && nav){
    navToggle.addEventListener('click', () => nav.classList.toggle('is-open'));
  }

  const header = document.querySelector('[data-header]');
  const onScroll = () => {
    if(header) header.classList.toggle('is-scrolled', window.scrollY > 10);
  };
  onScroll();
  window.addEventListener('scroll', onScroll, {passive:true});

  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if(entry.isIntersecting){
        entry.target.classList.add('is-visible');
        observer.unobserve(entry.target);
      }
    });
  }, {threshold:0.15});
  document.querySelectorAll('.reveal').forEach(el => observer.observe(el));

  const countObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if(!entry.isIntersecting) return;
      const el = entry.target;
      const target = Number(el.getAttribute('data-count')) || 0;
      let current = 0;
      const steps = 34;
      const increment = target / steps;
      const timer = setInterval(() => {
        current += increment;
        if(current >= target){ current = target; clearInterval(timer); }
        el.textContent = Math.round(current).toLocaleString();
      }, 24);
      countObserver.unobserve(el);
    });
  }, {threshold:0.65});
  document.querySelectorAll('[data-count]').forEach(el => countObserver.observe(el));
})();
