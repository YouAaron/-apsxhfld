function updateBudgetValue(val) {
    document.getElementById('budgetValue').innerText = Number(val).toLocaleString();
}

function setBudget(val) {
    const slider = document.getElementById('budget');
    slider.value = val;
    updateBudgetValue(val);
}

async function getLoadout() {
    const budget = document.getElementById('budget').value;
    const style = document.getElementById('style').value;
    
    const loading = document.getElementById('loading');
    const result = document.getElementById('result');
    const btn = document.getElementById('submit-btn');
    
    btn.disabled = true;
    btn.innerText = "계산 중...";
    loading.classList.remove('hidden');
    result.classList.add('hidden');
    
    try {
        const response = await fetch('/api/recommend', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ budget, style })
        });
        
        const data = await response.json();
        const loadout = data.loadout;
        const briefing = data.briefing || {};
        
        const formatItem = (item) => item ? item : { name: "해당 예산/스타일 아이템 없음", price: 0 };
        
        const gun = formatItem(loadout.gun);
        const armor = formatItem(loadout.armor);
        const helmet = formatItem(loadout.helmet);
        const rig = formatItem(loadout.rig);
        
        document.getElementById('res-style-badge').innerText = briefing.style_label || style;
        document.getElementById('res-comment').innerText = briefing.comment || "";
        document.getElementById('res-ammo').innerText = briefing.recommended_ammo || "-";

        document.getElementById('res-gun-name').innerText = gun.name;
        document.getElementById('res-gun-price').innerText = gun.price.toLocaleString() + " ₽";
        
        document.getElementById('res-armor-name').innerText = armor.name;
        document.getElementById('res-armor-price').innerText = armor.price.toLocaleString() + " ₽";
        
        document.getElementById('res-helmet-name').innerText = helmet.name;
        document.getElementById('res-helmet-price').innerText = helmet.price.toLocaleString() + " ₽";
        
        document.getElementById('res-rig-name').innerText = rig.name;
        document.getElementById('res-rig-price').innerText = rig.price.toLocaleString() + " ₽";
        
        document.getElementById('res-remaining').innerText = (data.remaining_budget || 0).toLocaleString();
        document.getElementById('res-total').innerText = data.total_cost.toLocaleString();
        
        loading.classList.add('hidden');
        result.classList.remove('hidden');
        
    } catch(e) {
        console.error(e);
        alert('데이터를 분석하는 중 오류가 발생했습니다.');
        loading.classList.add('hidden');
    } finally {
        btn.disabled = false;
        btn.innerText = "무장 추천받기";
    }
}
