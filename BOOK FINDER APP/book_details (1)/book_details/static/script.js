// script.js

function searchBook() {
  const isbn = document.getElementById('isbn').value.trim();
  if (!isbn) {
    alert('Please enter an ISBN');
    return;
  }

  // Show loading state
  const searchBtn = document.querySelector('button[onclick="searchBook()"]');
  const originalBtnText = searchBtn.textContent;
  searchBtn.textContent = 'Searching...';
  searchBtn.disabled = true;

  fetch('/search_book', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: `isbn=${encodeURIComponent(isbn)}`
  })
  .then(response => {
    if (!response.ok) {
      throw new Error('Network response was not ok');
    }
    return response.json();
  })
  .then(data => {
    if (data.error) {
      throw new Error(data.error);
    }
    updateBookDataUI(data);
  })
  .catch(error => {
    console.error('Error:', error);
    alert(`Error: ${error.message}`);
  })
  .finally(() => {
    searchBtn.textContent = originalBtnText;
    searchBtn.disabled = false;
  });
}

function updateBookDataUI(data) {
  const sourceElement = document.getElementById('source');
  if (sourceElement) {
    sourceElement.textContent = `Source: ${data.source}`;
    sourceElement.style.display = 'block';
  }

  if (document.getElementById('result')) {
    document.getElementById('result').style.display = 'block';
  }

  const fields = [
    'title', 'authors', 'publisher', 'published_date', 'categories', 'description',
    'page_count', 'language', 'kind', 'industry_identifiers'
  ];

  fields.forEach(id => {
    if (document.getElementById(id)) {
      document.getElementById(id).value = data.book[id] || '';
    }
  });

  ['rack', 'book_number', 'department'].forEach(id => {
    if (document.getElementById(id)) {
      document.getElementById(id).value = data.storage[id] || '';
    }
  });

  if (data.image && document.getElementById('bookImage')) {
    document.getElementById('bookImage').src = `data:image/jpeg;base64,${data.image}`;
    document.getElementById('bookImage').style.display = 'block';
  } else if (document.getElementById('bookImage')) {
    document.getElementById('bookImage').style.display = 'none';
  }

  if (document.getElementById('imageBase64')) {
    document.getElementById('imageBase64').value = data.image || '';
  }
}

function saveBook() {
  const book = {
    isbn: document.getElementById("isbn").value,
    title: document.getElementById("title").value,
    authors: document.getElementById("authors").value,
    publisher: document.getElementById("publisher").value,
    published_date: document.getElementById("published_date").value,
    description: document.getElementById("description").value,
    categories: document.getElementById("categories").value,
    page_count: document.getElementById("page_count")?.value || '',
    language: document.getElementById("language")?.value || '',
    kind: document.getElementById("kind")?.value || '',
    industry_identifiers: document.getElementById("industry_identifiers")?.value || ''
  };

  const storage = {
    rack: document.getElementById("rack")?.value || '',
    book_number: document.getElementById("book_number")?.value || '',
    department: document.getElementById("department")?.value || ''
  };

  const image = document.getElementById("imageBase64")?.value || '';

  fetch("/save_book", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ book, storage, image })
  })
    .then(res => res.json())
    .then(data => {
      if (data.error) {
        alert(data.error);
      } else {
        alert(data.message || "Saved successfully");
        clearFields();
      }
    });
}

function clearFields() {
  const fields = [
    "isbn", "title", "authors", "publisher", "published_date", "categories", "description",
    "page_count", "language", "kind", "industry_identifiers",
    "rack", "book_number", "department", "imageBase64"
  ];

  fields.forEach(id => {
    if (document.getElementById(id)) {
      document.getElementById(id).value = "";
    }
  });

  if (document.getElementById("source")) {
    document.getElementById("source").textContent = "";
    document.getElementById("source").style.display = "none";
  }
  if (document.getElementById("bookImage")) {
    document.getElementById("bookImage").style.display = 'none';
  }
  if (document.getElementById("result")) {
    document.getElementById("result").style.display = 'none';
  }
}

function filterBooks() {
  const filterType = document.getElementById("filterType")?.value.toLowerCase();
  const searchTerm = document.getElementById("searchInput")?.value.toLowerCase();
  const rows = document.querySelectorAll("#bookTable tr");
  const colIndex = {
    title: 1,
    authors: 2,
    publisher: 3,
    language: 4,
    categories: 5
  }[filterType] + 1;

  rows.forEach(row => {
    const cell = row.querySelector(`td:nth-child(${colIndex})`);
    if (cell) {
      const text = cell.textContent.toLowerCase();
      row.style.display = text.includes(searchTerm) ? "" : "none";
    }
  });
}