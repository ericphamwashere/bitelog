const dialog = document.getElementById("review-dialog");

document.querySelectorAll("[data-review-url]").forEach(button => {
  button.addEventListener("click", () => {
    const rating = Number(button.dataset.rating || 0);
    document.getElementById("review-form").action = button.dataset.reviewUrl;
    document.getElementById("review-dialog-title").textContent = rating ? "Edit your review" : "Add a review";
    document.getElementById("save-review").textContent = rating ? "Save changes" : "Submit review";
    document.getElementById("review-description").value = button.dataset.description || "";
    document.querySelectorAll('.star-picker input').forEach(input => { input.checked = Number(input.value) === rating; });
    updateStars(rating);
    dialog.showModal();
  });
});
document.querySelectorAll("#close-review, #cancel-review").forEach(button => {
  button.addEventListener("click", () => dialog.close());
});

function updateStars(rating) {
  document.querySelectorAll(".star-choice").forEach(choice => {
    choice.classList.toggle("selected", Number(choice.querySelector("input").value) <= rating);
  });
  document.getElementById("rating-hint").textContent = rating ? rating + " out of 5 stars" : "Choose 1 to 5 stars";
}

document.querySelector(".star-picker").addEventListener("change", event => updateStars(Number(event.target.value)));

document.querySelectorAll(".delete-review").forEach(form => {
  form.addEventListener("submit", event => {
    if (!confirm("Delete your review? This cannot be undone.")) event.preventDefault();
  });
});
