import pytest

from app.demand_forecasting import (
    accuracy_metrics, forecast_demand, rolling_backtest,
)
from app.inventory_intelligence import (
    abc_xyz_classification, days_of_inventory, economic_order_quantity,
    reorder_point, safety_stock, stockout_risk,
)


def test_forecast_baselines_are_deterministic():
    result = forecast_demand([10, 12, 14, 16, 18, 20, 22], horizon=3, window=3)
    assert result["selected"]["forecast"] == [20.6667, 20.6667, 20.6667]
    assert result["selected"]["method"] == "weighted_moving_average"


def test_seasonal_naive_repeats_last_season():
    result = forecast_demand([1, 2, 3, 4, 5, 6], horizon=4, season_length=2)
    assert result["selected"]["forecast"] == [5.0, 6.0, 5.0, 6.0]


def test_forecast_metrics_and_zero_actual_mape_handling():
    result = accuracy_metrics([0, 10, 20], [1, 12, 18])
    assert result["mae"] == 1.6667
    assert result["mape_excluded_zero_actuals"] == 1
    assert result["mape_percent"] == 15.0


def test_rolling_backtest_uses_only_prior_observations():
    result = rolling_backtest([10, 10, 10, 20, 20], minimum_train_size=3, window=2)
    assert result["actual"] == [20.0, 20.0]
    assert result["predicted"] == [10.0, 15.0]


def test_forecast_rejects_invalid_history():
    with pytest.raises(ValueError):
        forecast_demand([1, -2, 3])


def test_inventory_calculators():
    assert safety_stock(2, 9, 1.65)["safety_stock_units"] == 9.9
    assert reorder_point(10, 5, 20)["reorder_point_units"] == 70.0
    assert economic_order_quantity(1200, 50, 4)["eoq_units"] == 173.2051
    assert days_of_inventory(100, 10)["days_of_inventory"] == 10.0


def test_stockout_risk_compares_cover_with_lead_time():
    assert stockout_risk(50, 10, 5)["risk_level"] == "MEDIUM"
    assert stockout_risk(50, 10, 3)["risk_level"] == "LOW"


def test_abc_xyz_classification_is_stable():
    result = abc_xyz_classification([
        {"sku": "B", "annual_consumption_value": 20, "demand_history": [10, 10, 10]},
        {"sku": "A", "annual_consumption_value": 80, "demand_history": [8, 10, 12]},
    ])
    assert result[0]["sku"] == "A"
    assert result[0]["abc"] == "A"
    assert result[0]["xyz"] == "X"
