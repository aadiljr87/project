<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

<div class="panel">
    <h3>Churn Risk Analytics</h3>
    <canvas id="churnChart" style="max-height: 250px;"></canvas>
</div>

<form action="/predict" method="POST">
    <input type="hidden" name="customer_id" id="hidden_cust_id">
    <button type="submit">Run Hybrid Analysis</button>
</form>

<script>
    // Stats Pie Chart Logic
    const ctx = document.getElementById('churnChart').getContext('2d');
    new Chart(ctx, {
        type: 'pie',
        data: {
            labels: ['Avg Risk', 'Safe Zone'],
            datasets: [{
                data: [{{ avg_risk }}, 100 - {{ avg_risk }}],
                backgroundColor: ['#ef4444', '#22c55e']
            }]
        }
    });

    // Auto-fill logic (Unga old feature)
    document.getElementById('cust_id').addEventListener('blur', function() {
        const id = this.value;
        if(id) {
            fetch('/get_customer/' + id)
            .then(res => res.json())
            .then(data => {
                if(!data.error) {
                    document.getElementById('hidden_cust_id').value = id;
                    document.getElementById('sub').value = data.Subscription_Duration_Months;
                    document.getElementById('rec').value = data.Last_Purchase_Days_Ago;
                    document.getElementById('spend').value = data.Monthly_Spend;
                    document.getElementById('calls').value = data.Customer_Support_Calls;
                    document.getElementById('sat').value = data.Satisfaction_Score;
                }
            });
        }
    });
</script>