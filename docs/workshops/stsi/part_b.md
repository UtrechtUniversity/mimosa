---
variable_context: accreu_sectoral
---

# Part B: extending MIMOSA

For the second part of the assignment, you will extend MIMOSA. Choose a topic you find
interesting, and that is missing in MIMOSA, or that you want to change/improve in the
current version of MIMOSA. Below are some ideas to get you started. You can also come
up with your own idea.


## Steps for this assignment

1. Choose a topic from the topics below – or choose your own idea.
2. Find 3-5 sources in the literature that describe your topic and its relation to climate change. You can use scientific articles, reports, or other sources. Make sure to include the references in your report.
3. Formulate a research question that you want to answer with your extension. This should be a question that is relevant for climate change and/or climate policy, and that can be answered with MIMOSA. [Tips for formulating a research question](./research_questions.pdf)       
4. Using the literature review from step 2, define a simple relationship for your new variable. Make an overview of which data you need, where to get it, and how to include it in MIMOSA.
5. In the MIMOSA causal loop diagram you made last week, identify where your new component fits in the model. Which variables will you add, how do they depend on existing variables, and which existing variables will depend on your new variable? Keep the extension as simple as possible, but not too simple.
6. Implement your new component in MIMOSA, following the steps in the guided exercise. You should at least add one or several variables and define their relationship to existing variables. 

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

7. Run MIMOSA with at least two distinct scenarios (for example, a no-policy run and a CBA run or a carbon budget run), in a way that 
    illustrates how your variable(s) change for different assumptions.

    ??? info "Having trouble implementing your proposed changes in MIMOSA?"

        If you find it is too difficult to implement your variables and equations in MIMOSA, it is also possible to calculate your variables
        ex-post, using only the MIMOSA output. You can do this in Python, Excel, or other software of your choice. In this case, make sure
        to first run at least two distinct scenarios, and calculate your extended variables for both scenarios. The downside is that your
        extension can then, by definition, not affect the dynamics of MIMOSA.

        Keep in mind that the preferred method is still direct implementation in MIMOSA, which likely leads to a higher grade. 

8. Report your findings in a short report, including the relevant part of your causal loop diagram, the literature
    review, and the results of your new component for the different scenarios of step 5. Your report should also contain the exact equations you implemented/changed in MIMOSA.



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


[:octicons-arrow-right-24: Follow the guided example on how to extend MIMOSA](part_b_guided_example.md){.md-button}