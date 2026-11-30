const dialog = document.getElementById("review-dialog");

document.getElementById("add-review").addEventListener("click", () => dialog.showModal());
document.querySelectorAll("#close-review, #cancel-review").forEach(button => {
  button.addEventListener("click", () => dialog.close());
});

document.querySelector(".star-picker").addEventListener("change", event => {
  const rating = Number(event.target.value);
  document.querySelectorAll(".star-choice").forEach(choice => {
    choice.classList.toggle("selected", Number(choice.querySelector("input").value) <= rating);
  });
  document.getElementById("rating-hint").textContent = rating + " out of 5 stars";
});
