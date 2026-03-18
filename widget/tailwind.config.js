/** @type {import('tailwindcss').Config} */
export default {
  content: ['./src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        hc: {
          black: '#000000',
          tan: '#C4A77D',
          cream: '#FFF8F0',
          white: '#FFFFFF',
        },
      },
    },
  },
  plugins: [],
  prefix: 'hc-',
};
