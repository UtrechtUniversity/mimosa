---
variable_context: accreu_sectoral
---

For the first part of this assignment, you will do several MIMOSA runs to investigate the economic impacts of climate change, and how these are affected by different policy choices. You will also investigate the effect of different effort sharing approaches on the distribution of mitigation costs across regions. 

**What to hand in:** a short report with your answers to the questions on this page (marked with a :octicons-question-16: icon).

## Cost-benefit analysis: optimal temperature and benefit-cost ratio

For this exercise, you will do two runs of MIMOSA: a no-policy run, and a cost-benefit analysis (CBA) run. The no-policy run will give a sense of the economic impacts of climate change if we don't do any policy, while the CBA run will allow you to find the optimal temperature target and get a sense of the residual damages and mitigation costs.

#### Step 1: Running MIMOSA

!!! tip "Task: Run MIMOSA"

    Create a new Python file, and using the code below, run both a no-policy run and a cost-benefit analysis (CBA) run.

    === "Run 1: No-policy run"

        This code will do a no-policy run. Since there is nothing to optimise, the code will do a *simulation*, and not an *optimisation* run.

        ```python
        --8<-- "docs/workshops/stsi/runs/run_nopolicy.py"
        ```

    === "Run 2: Cost-benefit run"

        Now that you have run a no-policy run, you can run MIMOSA in optimisation mode. This will allow you to find the cost-optimal temperature and benefit-cost ratio for the given parameters.

        ```python
        --8<-- "docs/workshops/stsi/runs/run_cba.py"
        ```

    !!! note

        Note that by default, MIMOSA runs until the year 2150. However, for the purpose of these exercises, we will only look at the results until 2100. The reason MIMOSA runs until 2150 is to avoid end-of-horizon effects in the optimisation.

#### Step 2: Analyse the results

The code will produce a CSV file with the results of the run. The file is saved in the `output` folder. You can either open the CSV file (e.g. `output/run_nopolicy.csv`) in Excel/Python, or you can use the MIMOSA Dashboard. Open the [MIMOSA Dashboard](https://dashboard-mimosa.onrender.com/) and drag and drop the CSV file into the dashboard. This will allow you to visualise the results of the simulation. You can also drag and drop multiple files to compare the results of different runs: try dropping both `run_nopolicy.csv` and `run_cba.csv` to compare the results of the no-policy run and the CBA run.

In the dashboard, a lot of information is already shown in the various tabs. You can also go to the tab "All variables" to show any variable present in the output file.

!!! question "Question 1: global costs and benefits"

    Investigate the following policy-relevant questions:

    * **Q1a:** What is the cost-optimal temperature in 2100? And how high does temperature rise in 2100 without any policy?
    * **Q1b:** How big are the *global* (market and non-market) damages from climate change in 2050 and 2100 in the no-policy run, and in the CBA run? *Hint: look at varref::accreu_sectoral::market_and_non_market_damage_costs.* **TODO: Make global** What does *market* and *non-market* mean in this context?
    * **Q1c:** Using the results from Q1b, calculate how much damages are avoided in the CBA run compared to the no-policy run.
    * **Q1d:** How big are the *global* mitigation costs (varref::accreu_sectoral::global_mitigation_costs) in 2050 and 2100 in the CBA run? And how does this compare to the avoided damages? Calculate the benefit-cost ratio (BCR) for 2050 and 2100. What does this say about the distribution of costs and benefits over time?

!!! question "Question 2: regional differences"

    Choose two regions: one from the Global North, one from the Global South (see the [regions documentation](../../components/regions.md) for the full list of regions).

    * **Q2a:** For both regions, compare the damage costs, avoided damages, and mitigation costs in 2100. What are the benefit-cost ratios for these two regions?

#### Step 3: Tweak parameters:

Rerun MIMOSA with different parameters. Have a look at the [parameter reference](../../parameters.md) to see which parameters you can change. Interesting parameters could be:

- [`params["economics"]["PRTP"]`](#param__economics.PRTP): The discount rate (pure rate of time preference). Choose values between 0.00 (low end) and 0.03 (high end). The default is 0.015 (corresponding to 1.5%/year).
- [`params["economics"]["damages"]["scale factor"]`](#param__economics.damages.scale%20factor): Scale the damages up or down to see the effect of higher or lower damages. This multiplies all market damages (riverine flooding, labour productivity, sea-level rise). The default is 1.0. Example sensitivity values could be 0.5 (half the damages) or 2.0 (double the damages).
- [`params["temperature"]["TCRE"]`](#param__temperature.TCRE): The transient climate response to cumulative emissions. Choose values between 0.42&nbsp;&deg;C/TtCO<sub>2</sub> (low end) and 0.82&nbsp;&deg;C/TtCO<sub>2</sub> (high end). The default is 0.62&nbsp;&deg;C/TtCO<sub>2</sub> (corresponding to the median).

!!! question "Question 3: sensitivity analysis"

    * **Q3a:** Choose one of the parameters above, or another parameter of your choice, and rerun MIMOSA with two values of that parameter, different than the default. Briefly explain what this parameter means and why you choose this parameter. What normative judgement does this parameter reflect?
    * **Q3b:** What is the new cost-optimal temperature target? 
    * **Q3c:** Make a small causal loop diagram to explain why the change in parameter leads to a different optimal temperature target. *Hint: what does your parameter affect, and how does that affect the optimal temperature target?* If you choose the TCRE as parameter, also include the cumulative emissions until 2100 in your reflection.
