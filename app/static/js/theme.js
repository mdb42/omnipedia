document.addEventListener('DOMContentLoaded', () => {
    const toggleThemeButton = document.createElement('button');
    toggleThemeButton.textContent = 'Toggle theme';
    toggleThemeButton.style.marginLeft = '1rem';
    toggleThemeButton.addEventListener('click', () => {
      if (document.documentElement.getAttribute('data-theme') === 'dark') {
        document.documentElement.setAttribute('data-theme', 'light');
        localStorage.setItem('theme', 'light');
        toggleThemeButton.textContent = 'Switch to Dark Mode';
      } else {
        document.documentElement.setAttribute('data-theme', 'dark');
        localStorage.setItem('theme', 'dark');
        toggleThemeButton.textContent = 'Switch to Light Mode';
      }
    });
  
    document.querySelector('nav').appendChild(toggleThemeButton);
  
    // Set the initial theme based on user's preference or default to light mode
    const storedTheme = localStorage.getItem('theme');
    if (storedTheme) {
      document.documentElement.setAttribute('data-theme', storedTheme);
      toggleThemeButton.textContent =
        storedTheme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode';
    } else if (userPrefersDark) {
      document.documentElement.setAttribute('data-theme', 'dark');
      toggleThemeButton.textContent = 'Switch to Light Mode';
    } else {
      document.documentElement.setAttribute('data-theme', 'light');
      toggleThemeButton.textContent = 'Switch to Dark Mode';
    }
  });
  