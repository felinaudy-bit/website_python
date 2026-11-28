
(() => {
  const grid = document.getElementById('productGrid');

  if (!grid) return;

  const search = document.getElementById('searchProduct');
  const sort = document.getElementById('sortProduct');
  const empty = document.getElementById('emptySearch');

  const chips = [
    ...document.querySelectorAll('.filter-chip')
  ];

  let category = 'Semua';

  function updateProducts() {
    const term = search.value
      .trim()
      .toLocaleLowerCase('id');

    const cards = [
      ...grid.querySelectorAll('.product-card')
    ];

    // Filter produk
    cards.forEach(card => {
      const name = (card.dataset.name || '')
        .toLocaleLowerCase('id');

      const matchesText =
        name.includes(term) ||
        card.textContent.toLocaleLowerCase('id')
          .includes(term);

      const matchesCategory =
        category === 'Semua' ||
        card.dataset.category === category;

      card.hidden = !(matchesText && matchesCategory);
    });

    // Ambil produk yang terlihat
    const visible = cards.filter(
      card => !card.hidden
    );

    // Urutkan produk
    const mode = sort.value;

    visible.sort((a, b) => {
      const priceA = Number(a.dataset.price) || 0;
      const priceB = Number(b.dataset.price) || 0;

      if (mode === 'low') {
        return priceA - priceB;
      }

      if (mode === 'high') {
        return priceB - priceA;
      }

      if (mode === 'name') {
        return (a.dataset.name || '')
          .localeCompare(b.dataset.name || '', 'id');
      }

      return cards.indexOf(a) - cards.indexOf(b);
    });

    // Tampilkan hasil pengurutan
    visible.forEach(card => {
      grid.appendChild(card);
    });

    // Pesan jika produk tidak ditemukan
    if (empty) {
      empty.hidden = visible.length !== 0;
    }
  }

  // Fitur pencarian
  if (search) {
    search.addEventListener('input', updateProducts);
  }

  // Fitur pengurutan
  if (sort) {
    sort.addEventListener('change', updateProducts);
  }

  // Filter kategori
  chips.forEach(chip => {
    chip.addEventListener('click', () => {
      category = chip.dataset.category;

      chips.forEach(item => {
        item.classList.toggle(
          'active',
          item === chip
        );
      });

      updateProducts();
    });
  });

  // Fitur melihat detail produk
  document.querySelectorAll('.quick-view')
    .forEach(button => {
      button.addEventListener('click', () => {
        const card = button.closest('.product-card');

        if (!card) return;

        const name =
          card.querySelector('h3')?.textContent || 'Produk';

        const price =
          card.querySelector('.product-bottom strong')
            ?.textContent || 'Harga tidak tersedia';

        const info =
          button.dataset.info || 'Tidak ada informasi tambahan';

        window.alert(
          `${name}\n${price}\n\n${info}`
        );
      });
    });

  // Jalankan filter pertama kali
  updateProducts();

})();
