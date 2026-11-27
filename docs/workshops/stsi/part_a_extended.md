

## Exercise 2A: impact sectors and adaptation

In the first exercise, you analysed the interplay between climate impacts and mitigation. In this exercise, you will further decompose the sources of climate impacts, and analyse the effect of adaptation.

#### Step 1: Decomposition of climate impacts

!!! question "Question 4: decomposition of climate impacts"

    For this question, use the no-policy run you did in the first exercise.

    * **Q4a:** For the two regions you chose in the previous exercise, compare the damage costs in 2050 and 2100 for the three impact sectors (riverine flooding, labour productivity, and sea-level rise). Which sector is most important for each region? How does this compare to the global picture?

#### Step 2: Including adaptation

!!! tip "Task: Run MIMOSA with adaptation"

    Now that you have analysed the decomposition of climate impacts without adaptation and mitigation, you can analyse the effect of adaptation. Run the following two scenarios:

    === "Run 3: Adaptation-only run"

        In the adaptation only scenario, the only policy response to climate change is through adaptation. The model optimises the regional adaptation costs for each sector, and uses these to reduce the damages in each sector according to the adaptation level. No mitigation is undertaken.

        ```python
        --8<-- "docs/workshops/stsi/runs/run_accreu_ada.py"
        ```

    === "Run 4: Mitigation and adaptation run"

        Here, a cost-benefit analysis is carried out in which adaptation and mitigation policies are implemented simultaneously. As such, the model weighs expenditures on adaptation and mitigation against one another. 

        ```python
        --8<-- "docs/workshops/stsi/runs/run_accreu_mit_ada_joint.py"
        ```

        !!! warning 

            This scenario can take longer to run, because the optimisation is more complex. Instead of just optimising the mitigation level for each region and time, it also needs to optimise the adaptation costs for each region, sector, and time simultaneously.

!!! question "Question 5: effect of adaptation"

    * **Q5a:** In the adaptation-only scenario, how much lower are the *global* damage costs in 2100 compared to the no-policy run? How much are the *global* adaptation costs? What is the benefit-cost ratio for adaptation?
    * **Q5b:** Is the effect of adaptation similar across the three impact sectors (riverine flooding, labour productivity, and sea-level rise)? Which sector benefits most from adaptation? Do you think this is realistic? Why or why not?
    * **Q5c:** In the "mitigation and adaptation" scenario, how much lower are the *global* damage costs in 2100 compared to the no-policy run. How do the adaptation costs compare to the mitigation costs? 
    * **Q5d:** The mitigation and adaptation are optimised simultaneously in that scenario. How does the optimal end-of-century temperature compare to the mitigation-only scenario from exercise 1? Why is it the same/different?

## Exercise 2B: effort sharing and equity

In the next exercise, you will run MIMOSA with different effort sharing approaches. Contrary to the previous exercise, you will not do a CBA run, but a fixed carbon budget. We will choose a carbon budget of 700 GtCO<sub>2</sub>, and run MIMOSA with different effort sharing approaches.

#### Step 1: Run MIMOSA

!!! tip "Task: Run MIMOSA with effort sharing approach"

    For this exercise, you will again do two runs: one with an effort-sharing regime of your choice, and one with the typical cost-minimising approach (default in most IAMs).

    === "Run 1: Effort sharing regime"

        First, choose which effort sharing regime you want to use. You can choose between:

        * [`"equal_mitigation_costs"`](../../components/effortsharing.md#equal-mitigation-costs)
        * [`"equal_total_costs"`](../../components/effortsharing.md#equal-total-costs)
        * [`"per_cap_convergence"`](../../components/effortsharing.md#per-capita-convergence)
        * [`"ability_to_pay"`](../../components/effortsharing.md#ability-to-pay)
        * [`"equal_cumulative_per_cap"`](../../components/effortsharing.md#equal-cumulative-per-capita-emissions)

        More information about these regimes can be found at the [Effort sharing](../../components/effortsharing.md) page in the documentation, or in [van den Berg et al. (2020)](https://doi.org/10.1007/s10584-019-02368-y) (specifically, [Table 1](https://link.springer.com/article/10.1007/s10584-019-02368-y/tables/1)).

        Then, run the following code where you change the variable `regime`.

        ```python hl_lines="3 6"
        --8<-- "docs/workshops/stsi/runs/run_effortsharing.py"
        ```

        1. Change this variable with the chosen option.

    === "Run 2: Cost-minimising regime"

        Next, run MIMOSA with the cost-minimising regime. There is no need for emission trading, so simply use the following code:

        ```python
        --8<-- "docs/workshops/stsi/runs/run_noregime.py"
        ```

#### Step 2: Effect on equity

!!! question "Question 4: Attributed mitigation costs and equity"

    * **Q4a:** Briefly describe the chosen effort sharing regime in your own words, and describe which equity aspects it takes into account, and which ones not.
    * **Q4b:** For the two chosen regions in exercise 1, compare the [mitigation costs](#var__mitigation_costs) in 2050 and 2100. How do these costs compare to the global mitigation costs?
    * **Q4c:** And how do they compare to the cost-benefit run from exercise 1?

#### Step 3: Effect on sovereignty

!!! question "Question 5: Sovereignty and trading of emission reductions"

    When emission trading is enabled, each region's attributed [`mitigation_costs_abs`](#var__emissiontrade::mitigation_costs_abs) consist of its [`domestic_mitigation_costs_abs`](#var__emissiontrade::domestic_mitigation_costs_abs) plus its [`mitigation_cost_trading_balance`](#var__emissiontrade::mitigation_cost_trading_balance). A positive balance means that attributed costs and emission reductions exceed those occurring physically within the region: they need to pay for reductions in other regions; a negative balance means that they are lower: they receive money from other regions to finance their own mitigation effort.

    The sum of [`mitigation_cost_trading_balance`](#var__emissiontrade::mitigation_cost_trading_balance) across regions is always zero. However, to get a sense of how large the financial flows are each year, you can sum all positive values (or all negative values) of this variable.
    
    **Q5a:** How large are the global financial flows in 2050 and in 2100? How do they compare to global GDP in those years? Put this in the context of the 100 billion dollar pledge in the Paris Agreement. How realistic do you think your chosen effort sharing regime is?
