---
variable_context: accreu_sectoral
---

# Part B: extending MIMOSA

For the second part of the assignment, you will design an extension to MIMOSA and, optionally, implement it. Choose a topic you find
interesting, and that is missing in MIMOSA, or that you would want to change/improve in the
current version of MIMOSA. Below are some ideas to get you started. You can also come
up with your own idea.

There are two ways to complete Part B:

| Option | What you do | Grade |
| --- | --- | --- |
| Design only (default) | Steps 1-6, 8 and 9 below: literature review, research question, causal loop diagram, exact design of your extension, and report | Full marks for Part B |
| Design + implement | Everything in the design-only option, plus step 7: implement your extension in MIMOSA and run scenarios | Part B grade plus bonus points |

You can decide at any point, even after starting the implementation, to hand in only the design; you then simply forgo the bonus points.

## Steps for this assignment

1. Choose a topic from the topics below – or choose your own idea.
2. Find 3-5 sources in the literature that describe your topic and its relation to climate change. You can use scientific articles, reports, or other sources. Make sure to include the references in your report.
3. Formulate a research question that you want to answer with your extension. This should be a question that is relevant for climate change and/or climate policy, and that can be answered with MIMOSA. [Tips for formulating a research question](./research_questions.pdf)       
4. Using the literature review from step 2, define a simple relationship for your new variable. Make an overview of which data you need, where to get it, and how to include it in MIMOSA.
5. In the MIMOSA causal loop diagram you made last week, identify where your new component fits in the model. Which variables will you add, how do they depend on existing variables, and which existing variables will depend on your new variable? Keep the extension as simple as possible, but not too simple.
6. Specify your extension exactly (required for everyone): list each new variable and whether it is time- and/or region-dependent, and write the exact equations that link the new variables to each other and to the existing MIMOSA variables (use the names of the existing variables).

    <div class="grid cards" markdown>

    -   Easier:

        ---

        ![](../../assets/fig/stsi/existing_vs_new_simple.svg)

        Including a new variable that has no effect on other variables is easier to implement, but serves as an output-only variable.

    -   More interesting, but harder:

        ---

        ![](../../assets/fig/stsi/existing_vs_new_interesting.svg)

        If the new variable also has an effect on existing variables, the feedbacks in MIMOSA are also affected. This is more interesting, but can also be more difficult to implement.

    </div>

7. (Optional, bonus points) Implement your extension in MIMOSA, following the steps in the guided exercise. The minimum is one new variable and one equation; an output-only variable (see "Easier" above) is an acceptable minimal implementation. Then run MIMOSA with at least two distinct scenarios (for example, a no-policy run and a CBA run or a carbon budget run), in a way that
    illustrates how your variable(s) change for different assumptions.

    ??? info "Having trouble implementing your proposed changes in MIMOSA?"

        If you find it is too difficult to implement your variables and equations in MIMOSA, you can stay on the design-only option and calculate your variables
        ex-post, using only the MIMOSA output. You can do this in Python, Excel, or other software of your choice. In this case, make sure
        to run at least two distinct scenarios, and calculate your extended variables for both scenarios. The downside is that your
        extension can then, by definition, not affect the dynamics of MIMOSA.

        Only direct implementation in MIMOSA earns the bonus points of the design + implement option.

8. If you did not implement your extension (design-only option), describe the same two or more scenarios you would run, which MIMOSA output variables you would inspect, and the expected direction and rough magnitude of change of your new variables, justified directly from the equations of step 6.

9. Report your findings in a short report, including the relevant part of your causal loop diagram, the literature
    review, and the results of your new component for the scenarios of step 7 (design + implement) or the expected results of step 8 (design only). Your report should also contain the exact equations of your extension.

What to hand in?

*Everyone (design only):*

* Extended causal loop diagram
* Name of new variables, and whether they are time and/or region dependent
* The exact equations that link the variables to each other and the rest of the original MIMOSA model
* Overview of the data you need, where to get it, and how to include it in MIMOSA
* Short report: literature review, research question, expected results for your chosen scenarios, and the exact equations of your extension

*Additionally, for the bonus points (design + implement only):*

* Your implementation (code and configuration changes)
* The actual results of your new component for at least two scenarios



## Ideas for your own extension

The ideas below are grouped in four categories: mitigation and fairness, impacts and
adaptation, climate and sea-level rise, and economy and development pathways. Each
category contains a few example questions you could explore. You can also propose your
own idea, as long as it is not already included in MIMOSA.

<div class="grid cards" markdown>

-   #### :material-wind-turbine: Mitigation and fairness

    ---

    - **Who pays?** Compare fairness rules or propose a different way to share
      mitigation costs between regions.
    - **Lifestyle changes?** Explore ways to include lifestyle changes in the model, such as
      changes in diet.
    - **Reduce demand?** Represent lower energy or material demand and its effect
      on emissions and mitigation costs.
    - **Other improvement in mitigation**

    **How it works now:** [Mitigation costs and learning](../../components/mitigation.md),
    [effort-sharing](../../components/effortsharing.md),
    [emission trading](../../components/emissiontrading.md) and
    [emissions and temperature limits](../../components/emissions.md).

-   #### :material-home-flood: Impacts and adaptation 

    ---

    - **New impact sector**: Add a damage sector like agriculture, morbidity/health, or 
      ecosystem services, or explore biodiversity loss.
    - **Extreme events**: model the occurrence of extreme events like heatwaves,
      droughts, or cyclones, and how they produce damages.
    - **Who is affected?** Explore how the same warming causes different damages
      within regions, or how impacts are distributed across different groups.
    - **Where does water become scarce?** Compare regional water withdrawals
      with available freshwater under different warming pathways.
    - **Who gets loss and damage funding?** Compare how a fixed fund is split
      if regions are paid by total damages or by damages as a share of GDP.

    **How it works now:** [ACCREU sectors and adaptation](../../components/damages/accreu.md)
    and [welfare and inequality](../../components/welfare.md).

-   #### :material-waves-arrow-up: Climate and sea-level rise

    ---

    - **Different warming responses?** The current climate modules is simply a linear
      reponse of temperature to cumulative emissions. Explore different alternative
      approaches, for example by adding methane emissions besides CO2.
    - **Climate tipping points?** Add a simplified feedback that starts above a
      temperature threshold, such as extra emissions, faster ice loss, or slowing down of AMOC.
    - **Can coastal wetlands move inland?** Estimate how much wetland remains
      as seas rise under different assumptions about available land.

    **How it works now:** [Emissions and temperature](../../components/emissions.md)
    and [sea-level-rise contributions](../../components/sealevelrise.md).

-   #### :fontawesome-regular-money-bill-1: Economy and development pathways

    ---

    - **A different future?** Compare Shared Socioeconomic Pathways (SSPs), or
      supply your own population, GDP or baseline emissions assumptions.
    - **Lower growth or degrowth?** Explore alternative economic trajectories
      and their consequences for emissions, consumption and welfare.
    - **A different economy?** Change how investment, productivity or production
      affects GDP, and investigate changes to the production function.
    - **Whose consumption drives emissions?** For one traded product, compare
      assigning its production emissions to the regions that make it or use it.
    - **Who can meet basic needs?** Split regional consumption between two
      income groups and compare their shortfalls against a basic-needs threshold.

    **How it works now:** [GDP, investment and consumption](../../components/economics.md)
    and [welfare](../../components/welfare.md).

</div>

!!! info "What makes a good extension?"

    The extension you create should be relevant for the model: it should have a strong relation
    to climate change or climate policy. Its value should change depending on the variables in the model,
    or it should change existing variables themselves. 


[:octicons-arrow-right-24: Optional: guided example for the implementation (bonus points)](part_b_guided_example.md){.md-button}