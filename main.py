import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
import joblib
from collections import deque
import time  # Used in tick_time() - kept for potential future use or logging

class DynamicPricingEngine:
    def __init__(self, base_price=50.0, elasticity=-0.02, noise=0.1):
        """
        Initialize the dynamic pricing engine.
        Simulates shopper behavior and adjusts price in real-time.
        """
        self.base_price = base_price
        self.current_price = base_price
        self.elasticity = elasticity  # How sensitive demand is to price
        self.noise = noise            # Randomness to simulate real human behavior
        self.model = None             # Scikit-learn Linear Regression model
        self.recent_data = deque(maxlen=100)  # Rolling window for online learning
        self.is_holiday = False       # Holiday mode = more demand
        self.competitor_price = None  # Competitor's price (if known)
        self.time_left_in_sale = 5   # Hours left in sale (for urgency pricing)
        
        self._train_initial_model()   # Train first version of model on synthetic data

    def _train_initial_model(self):
        """Train initial demand prediction model using simulated data."""
        # Generate 500 random prices between $30 and $80
        prices = np.random.uniform(30, 80, 500)
        conversions = []
        
        # Simulate conversion (buy/don't buy) for each price
        for p in prices:
            conv_prob = max(0, 0.5 + self.elasticity * (p - 50) + np.random.randn() * self.noise)
            conversions.append(1 if np.random.rand() < conv_prob else 0)
        
        # Create DataFrame and train linear regression
        df = pd.DataFrame({'price': prices, 'conversion': conversions})
        self.model = LinearRegression()
        self.model.fit(df[['price']], df['conversion'])
        
        # Save model to disk (optional)
        joblib.dump(self.model, 'pricing_model.pkl')
        print("✅ Initial pricing model trained and saved.")

    def simulate_shopper(self, price):
        """Simulate whether a shopper buys at the given price."""
        # Base conversion probability based on price
        base_conv = max(0, 0.5 + self.elasticity * (price - 50))
        
        # Holiday boost: people shop more!
        if self.is_holiday:
            base_conv *= 1.5
        
        # Competitor pressure: if we're too expensive, fewer buy
        if self.competitor_price and price > self.competitor_price + 5:
            base_conv *= 0.7
        
        # Urgency effect: last hour = more impulse buys
        if self.time_left_in_sale <= 1:
            base_conv *= 1.3
        
        # Add small randomness to simulate real behavior
        noisy_conv = min(1.0, max(0, base_conv + np.random.randn() * 0.05))
        
        # Return 1 (bought) or 0 (didn’t buy)
        return 1 if np.random.rand() < noisy_conv else 0

    def observe_and_adjust(self):
        """Main function: observe shopper response → learn → adjust price."""
        # Step 1: Simulate one shopper interaction
        purchased = self.simulate_shopper(self.current_price)
        self.recent_data.append((self.current_price, purchased))
        
        # Step 2: Retrain model every 20 observations (online learning)
        if len(self.recent_data) >= 20 and len(self.recent_data) % 20 == 0:
            df_update = pd.DataFrame(list(self.recent_data), columns=['price', 'conversion'])
            self.model.fit(df_update[['price']], df_update['conversion'])
            print(f"🔄 Model retrained | Elasticity: {self.model.coef_[0]:.4f}")
        
        # Step 3: Predict current conversion rate
        pred_conv = self.model.predict([[self.current_price]])[0] if self.model else 0.5
        
        # Step 4: Simple price adjustment logic
        if pred_conv < 0.3:
            self.current_price = max(30, self.current_price - 2)  # Too few buyers? Lower price!
        elif pred_conv > 0.5:
            self.current_price = min(80, self.current_price + 1)  # Too many buyers? Raise price!
        
        # Step 5: React to competitor
        if self.competitor_price and self.current_price > self.competitor_price + 10:
            self.current_price = self.competitor_price + 5  # Stay competitive!
        
        # Step 6: Last-hour fire sale
        if self.time_left_in_sale <= 1:
            self.current_price = max(30, self.current_price * 0.9)  # 10% discount!
        
        # Return current state for dashboard
        return {
            'price': round(self.current_price, 2),
            'purchased': purchased,
            'predicted_conversion': round(pred_conv, 3),
            'elasticity_estimate': round(self.model.coef_[0], 4) if self.model else self.elasticity,
            'time_left': round(self.time_left_in_sale, 1),
            'is_holiday': self.is_holiday,
            'competitor_price': self.competitor_price
        }

    def toggle_holiday_mode(self):
        """Toggle holiday mode ON/OFF."""
        self.is_holiday = not self.is_holiday
        status = "ON 🎄" if self.is_holiday else "OFF"
        print(f"🎄 Holiday Mode: {status}")

    def set_competitor_price(self, price):
        """Set competitor's price."""
        self.competitor_price = price
        print(f"📉 Competitor Price Set: ${price}")

    def tick_time(self):
        """Simulate time passing (6 minutes per tick)."""
        if self.time_left_in_sale > 0:
            self.time_left_in_sale -= 0.1  # 0.1 hours = 6 minutes