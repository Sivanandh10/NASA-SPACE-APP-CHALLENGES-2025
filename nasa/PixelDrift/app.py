# app.py
from flask import Flask, request, jsonify
from flask_cors import CORS
import random
import requests # Make sure to run: pip install requests

app = Flask(__name__)
CORS(app)

# --- CONFIGURATION & API KEYS ---
# IMPORTANT: For production, use environment variables, not hardcoded keys.
DEEPSEEK_API_KEY = "sk-9628442554a640a5a5e56d902b7fb120"
DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"

# --- SIMULATION CONSTANTS ---
SIMULATED_BASE_TEMP = 35.0
COST_PER_SQ_M_CANOPY_USD = 25
COST_PER_SQ_M_ROOF_USD = 15
USD_TO_INR_RATE = 83
COOL_ROOF_BONUS_C = 1.0
COOL_ROOF_AREA_PERCENT = 0.3
SQ_M_TO_SQ_FT_CONVERSION = 10.764

def get_deepseek_suggestion(simulation_data):
    """
    Calls the DeepSeek API with simulation data to get a real AI suggestion.
    """
    if not DEEPSEEK_API_KEY:
        return "DeepSeek API key is not configured."

    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }
    
    # Create a detailed prompt for the AI model
    prompt = f"""
You are GreenScape AI, an expert urban planning assistant. A user has run a simulation for a heat resilience project.
Based on the following data, provide a concise, actionable, and encouraging recommendation in 2-3 sentences.
Speak directly to the user. Focus on the results and suggest the next logical step or a point of improvement.

**Simulation Data:**
- Project Area: {simulation_data['area_sq_m']:,} sq.m ({simulation_data['area_sq_ft']:,} sq.ft)
- Simulated Impervious Surfaces (Concrete/Asphalt): {simulation_data['impervious_percent']}%
- Intervention Plan: Increase Tree Canopy by {simulation_data['scenario_result']['canopy_target']}% and Implement Cool Roofs: {'Yes' if simulation_data['scenario_result']['cool_roofs'] else 'No'}
- Projected Temperature Reduction: {simulation_data['scenario_result']['temp_reduction_c']}°C
- New Heat Risk Score: {simulation_data['scenario_result']['new_risk_score']}/100
- Estimated Total Cost: ₹{simulation_data['scenario_result']['cost']:,}
- Estimated Annual Energy Savings: {simulation_data['scenario_result']['energy_savings_kwh']:,} kWh
- Estimated Annual Stormwater Runoff Reduction: {simulation_data['scenario_result']['stormwater_reduction_liters']:,} Liters

Your expert suggestion:
"""

    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": "You are a helpful urban planning assistant."},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 150,
        "temperature": 0.7,
    }

    try:
        response = requests.post(DEEPSEEK_API_URL, headers=headers, json=payload, timeout=20)
        response.raise_for_status() # Raise an exception for bad status codes (4xx or 5xx)
        data = response.json()
        return data['choices'][0]['message']['content'].strip()
    except requests.exceptions.RequestException as e:
        print(f"Error calling DeepSeek API: {e}")
        return "There was an issue connecting to the AI service. Please check the backend console."
    except (KeyError, IndexError):
        print(f"Unexpected API response format: {response.text}")
        return "The AI service returned an unexpected response. Please try again."


def run_enhanced_simulation(canopy_percent, cool_roofs_active):
    """
    Enhanced simulation with more 'real-time' data points and unit conversions.
    """
    # Base simulations
    base_impervious_percent = random.uniform(60, 90)
    simulated_area_sq_m = random.randint(20000, 80000) # 2 to 8 hectares
    
    # Unit Conversion
    simulated_area_sq_ft = simulated_area_sq_m * SQ_M_TO_SQ_FT_CONVERSION

    # Temperature calculation
    cooling_factor = 0.04 + (base_impervious_percent * 0.0004)
    temp_reduction_canopy = canopy_percent * cooling_factor
    temp_reduction_roofs = COOL_ROOF_BONUS_C if cool_roofs_active else 0
    total_temp_reduction = temp_reduction_canopy + temp_reduction_roofs
    new_temp = SIMULATED_BASE_TEMP - total_temp_reduction
    
    # Cost calculation
    new_canopy_area_sq_m = (canopy_percent / 100) * simulated_area_sq_m
    canopy_cost = (new_canopy_area_sq_m * COST_PER_SQ_M_CANOPY_USD) * USD_TO_INR_RATE
    roof_cost = 0
    if cool_roofs_active:
        roof_cost = (simulated_area_sq_m * COOL_ROOF_AREA_PERCENT * COST_PER_SQ_M_ROOF_USD) * USD_TO_INR_RATE
    total_cost = canopy_cost + roof_cost

    # Risk score
    new_risk = 90 - (total_temp_reduction / (SIMULATED_BASE_TEMP - 25.0)) * 100
    
    # NEW 'REAL-TIME' METRICS
    # Energy Savings: Assume 5 kWh saved per sq.m. per degree of cooling annually
    energy_savings_kwh = total_temp_reduction * simulated_area_sq_m * 5
    # Stormwater Runoff: Assume 1000 liters per sq.m of new canopy per year
    stormwater_reduction_liters = new_canopy_area_sq_m * 1000

    return {
        'area_sq_m': round(simulated_area_sq_m),
        'area_sq_ft': round(simulated_area_sq_ft),
        'impervious_percent': round(base_impervious_percent, 1),
        'scenario_result': {
            'canopy_target': canopy_percent,
            'cool_roofs': cool_roofs_active,
            'new_temp_c': round(new_temp, 2),
            'temp_reduction_c': round(total_temp_reduction, 2),
            'new_risk_score': max(20, round(new_risk)),
            'cost_breakdown': {'canopy': round(canopy_cost), 'roofs': round(roof_cost)},
            'cost': round(total_cost),
            'energy_savings_kwh': round(energy_savings_kwh),
            'stormwater_reduction_liters': round(stormwater_reduction_liters)
        }
    }

@app.route('/api/analyze', methods=['POST'])
def analyze_project():
    data = request.json
    canopy_percent = int(data.get('canopy_target', 10))
    cool_roofs_active = data.get('cool_roofs', False)

    # 1. Run the local simulation to get metrics
    simulation_data = run_enhanced_simulation(canopy_percent, cool_roofs_active)

    # 2. Call the external DeepSeek API with the simulation results
    ai_suggestion = get_deepseek_suggestion(simulation_data)

    # 3. Combine results and send back to frontend
    return jsonify({
        'status': 'success',
        'current_conditions': {
            'base_temp_c': SIMULATED_BASE_TEMP,
            'heat_risk_score': 90
        },
        'simulation_details': {
            'area_sq_m': simulation_data['area_sq_m'],
            'area_sq_ft': simulation_data['area_sq_ft'],
            'base_imperviousness': simulation_data['impervious_percent']
        },
        'scenario_result': simulation_data['scenario_result'],
        'ai_suggestion': ai_suggestion
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)