document.addEventListener('DOMContentLoaded', function () {
    const userName = document.querySelector('.user-name');
    const dropdownMenu = document.querySelector('.dropdown-menu');
  
    userName.addEventListener('click', function () {
      dropdownMenu.classList.toggle('show');
    });
  
    window.addEventListener('click', function (event) {
      if (!event.target.matches('.user-name')) {
        dropdownMenu.classList.remove('show');
      }
    });
  });