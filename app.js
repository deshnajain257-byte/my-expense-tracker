const txForm = document.getElementById("tx-form");
const txList = document.getElementById("tx-list");
const txDateInput = document.getElementById("tx-date");

txDateInput.value = new Date().toISOString().slice(0, 10);

async function loadTransactions() {
  const response = await fetch("/api/transactions");
  const transactions = await response.json();

  txList.innerHTML = "";

  if (transactions.length === 0) {
    const emptyItem = document.createElement("li");
    emptyItem.textContent = "No transactions yet. Add one above!";
    txList.appendChild(emptyItem);
    return;
  }

  for (const tx of transactions) {
    const li = document.createElement("li");
    const sign = tx.tx_type === "income" ? "+" : "-";
    li.textContent = `${tx.tx_date} | ${tx.title} (${tx.category}) : ${sign}${tx.amount}`;

    const delBtn = document.createElement("button");
    delBtn.textContent = "Delete";
    delBtn.className = "btn-delete";
    delBtn.addEventListener("click", () => deleteTransaction(tx.id));
    li.appendChild(delBtn);
    txList.appendChild(li);
  }
}
async function loadSummary() {
  const response = await fetch("/api/summary");
  const data = await response.json();

  document.getElementById("balance-val").textContent = data.balance.toFixed(2);
  document.getElementById("income-val").textContent = data.total_income.toFixed(2);
  document.getElementById("expense-val").textContent = data.total_expenses.toFixed(2);
  document.getElementById("budget-input").value = data.monthly_budget;
  document.getElementById("budget-text").textContent =
    `${data.total_expenses.toFixed(2)} spent of ${data.monthly_budget.toFixed(2)} (${data.budget_used_pct}%)`;

  const bar = document.getElementById("budget-bar");
  const alertText = document.getElementById("budget-alert");
  bar.style.width = `${Math.min(data.budget_used_pct, 100)}%`;
  bar.className = "progress-fill";
  alertText.textContent = "";

  if (data.budget_used_pct >= 100) {
    bar.classList.add("danger");
    alertText.textContent = "Warning: You have exceeded your monthly budget!";
  } else if (data.budget_used_pct >= 75) {
    bar.classList.add("warning");
    alertText.textContent = "Heads up: You have used over 75% of your monthly budget.";
  }
}

async function deleteTransaction(id) {
  const response = await fetch(`/api/transactions/${id}`, {
    method: "DELETE",
  });
  if (response.ok) {
    await loadTransactions();
    await loadSummary();
  }
}
txForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const newTx = {
    title: document.getElementById("tx-title").value.trim(),
    amount: parseFloat(document.getElementById("tx-amount").value),
    tx_type: document.getElementById("tx-type").value,
    category: document.getElementById("tx-category").value,
    tx_date: document.getElementById("tx-date").value,
  };

  const response = await fetch("/api/transactions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(newTx),
  });

  if (response.ok) {
    document.getElementById("tx-title").value = "";
    document.getElementById("tx-amount").value = "";
    await loadTransactions();
    await loadSummary();
  } else {
    alert("Could not save transaction. Check your inputs.");
  }
});
const budgetForm = document.getElementById("budget-form");
budgetForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const newBudget = parseFloat(document.getElementById("budget-input").value);
  const response = await fetch("/api/budget",{
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ monthly_budget: newBudget }),
  });
  if(response.ok){
    await loadSummary();
  }
});
loadTransactions();
loadSummary();
