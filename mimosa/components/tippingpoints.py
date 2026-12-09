"""
Model equations and constraints:
Tipping points
"""

from typing import Sequence
from mimosa.common import (
    AbstractModel,
    Param,
    Var,
    GeneralConstraint,
    GlobalEquation,
    NonNegativeReals,
    quant,
    ModelContext,
    soft_max,
    soft_min,
    soft_switch,
    value,
)


def get_constraints(
    m: AbstractModel, context: ModelContext
) -> Sequence[GeneralConstraint]:
    """Comments"""

    constraints = []

    # total temperature anomaly due solely to effects of crossing tipping thresholds
    # temperature anomaly above PIA from increasing GHGs is NOT included in this value
    m.total_tipping_anomaly_temp = Var(m.t, units=quant.unit("degC_above_PI"))

    # total CO2 emission anomaly due solely to effects of crossing tipping thresholds
    m.total_tipping_anomaly_emis = Var(m.t, units=quant.unit("emissions_unit"))

    # read in model structure specified by user to see which tipping elements should be included
    include_ALL = context.option("tippingpoints", "include ALL")
    include_AMAZ = context.option("tippingpoints", "include AMAZ")
    include_AMOC = context.option("tippingpoints", "include AMOC")
    include_AWSI = context.option("tippingpoints", "include AWSI")
    include_LABC = context.option("tippingpoints", "include LABC")
    include_PFAT = context.option("tippingpoints", "include PFAT")

    # if user specifies inclusion of AMAZ tipping element in model structure
    # OR if user specifies including of ALL tipping elements in model structure
    if include_AMAZ or include_ALL:
            # ALL the AMAZ stuff
            constraints.extend(get_AMAZ_constraints(m))
    else:
        m.tipping_emis_AMAZ = Param(
            m.t, units=quant.unit("emissions_unit"), initialize=0.0
        )


    # if user specifies inclusion of AMOC tipping element in model structure
    # OR if user specifies including of ALL tipping elements in model structure
    if include_AMOC or include_ALL:
            # ALL the AMOC stuff
            constraints.extend(get_AMOC_constraints(m))
    else:
        m.tipping_temps_AMOC = Param(
            m.t, units=quant.unit("degC_above_PI"), initialize=0.0
        )


    # if user specifies inclusion of AWSI tipping element in model structure
    # OR if user specifies including of ALL tipping elements in model structure
    if include_AWSI or include_ALL:
            # ALL the AWSI stuff
            constraints.extend(get_AWSI_constraints(m))
    else:
        m.tipping_temps_AWSI = Param(
            m.t, units=quant.unit("degC_above_PI"), initialize=0.0
        )


    # if user specifies inclusion of LABC tipping element in model structure
    # OR if user specifies including of ALL tipping elements in model structure
    if include_LABC or include_ALL:
            # ALL the LABC stuff
            constraints.extend(get_LABC_constraints(m))
    else:
        m.tipping_temps_LABC = Param(
            m.t, units=quant.unit("degC_above_PI"), initialize=0.0
        )


    # if user specifies inclusion of PFAT tipping element in model structure
    # OR if user specifies including of ALL tipping elements in model structure
    if include_PFAT or include_ALL:
        # ALL the PFAT stuff
        constraints.extend(get_PFAT_constraints(m))
    else:
        m.tipping_emis_PFAT = Param(
            m.t, units=quant.unit("emissions_unit"), initialize=0.0
        )



    #####################################################
    constraints.extend(
        [
            # total temperature anomaly from tipping is combination of all individual contributions
            GlobalEquation(
                m.total_tipping_anomaly_temp,
                lambda m, t: (
                    m.tipping_temps_AMOC[t]
                    + m.tipping_temps_AWSI[t]
                    + m.tipping_temps_LABC[t]
                ),
            ),

            # total CO2 emission anomaly from tipping is combination of all individual contributions
            GlobalEquation(
                m.total_tipping_anomaly_emis,
                lambda m, t: (
                    m.tipping_emis_AMAZ[t]
                    + m.tipping_emis_PFAT[t]
                ), 
            ),
        ]
    )

    return constraints



def get_AMAZ_constraints(m: AbstractModel):
    # variable for additional CO2 emission anomaly due to AMAZ tipping element
    m.tipping_emis_AMAZ = Var(m.t, units=quant.unit("emissions_unit"))
    # variable to store whether temperature at current timestep exceeds tipping threshold
    m.tipped_AMAZ = Var(m.t)
    # variable to store whether threshold has been crossed at any previous timestep
    m.tipped_state_AMAZ = Var(m.t)
    m.AMAZ_severity_quantile = Param(doc="::tippingpoints.AMAZ.severity_quantile")
    m.AMAZ_threshold = Param(doc="::tippingpoints.AMAZ.threshold")
    

    constraints = [
            GlobalEquation(
                m.tipping_emis_AMAZ,
                lambda m, t: (
                    calc_global_emis_AMAZ(
                        m.temperature[t-1],
                        m.tipped_state_AMAZ[t-1],
                        m.AMAZ_severity_quantile,
                        m.AMAZ_threshold,
                        m,
                    )
                    if t > 0
                    else 0
                ),
            ),

            GlobalEquation(
                m.tipped_AMAZ,
                lambda m, t: (
                    check_tipped_AMAZ(
                        m.temperature[t-1],
                        m.AMAZ_threshold,
                        m,
                    )
                    if t > 0
                    else 0 
                ),
            ),

            GlobalEquation(
                m.tipped_state_AMAZ,
                lambda m, t: (
                    check_tipped_state_AMAZ(
                        m.tipped_AMAZ[t-1],
                        m.tipped_state_AMAZ[t-1],
                        m,
                    )
                    if t > 0
                    else 0  
                ),
            ),
        ]

    return constraints



def get_AMOC_constraints(m: AbstractModel):
    # variable for additional GMST temperature anomaly due to AMOC tipping element
    m.tipping_temps_AMOC = Var(m.t, units=quant.unit("degC_above_PI"))
    # variable to store whether temperature at current timestep exceeds tipping threshold
    m.tipped_AMOC = Var(m.t)
    # variable to store whether threshold has been crossed at any previous timestep 
    m.tipped_state_AMOC = Var(m.t)
    m.AMOC_threshold = Param(doc="::tippingpoints.AMOC.threshold")
    

    constraints = [
            GlobalEquation(
                m.tipping_temps_AMOC,
                lambda m, t: (
                    calc_global_temp_AMOC(
                        m.tipped_state_AMOC[t-1],
                        m.AMOC_threshold,
                        m,
                    )
                    if t > 0
                    else 0
                ),
            ),

            GlobalEquation(
                m.tipped_AMOC,
                lambda m, t: (
                    check_tipped_AMOC(
                        m.temperature[t-1],
                        m.AMOC_threshold,
                        m,
                    )
                    if t > 0
                    else 0
                ),
            ),

            GlobalEquation(
                m.tipped_state_AMOC,
                lambda m, t: (
                    check_tipped_state_AMOC(
                        m.tipped_AMOC[t-1],
                        m.tipped_state_AMOC[t-1],
                        m,
                    )
                    if t > 0
                    else 0
                ),
            ),
        ]

    return constraints



def get_AWSI_constraints(m: AbstractModel):
    # variable for additional GMST temperature anomaly due to AWSI tipping element
    m.tipping_temps_AWSI = Var(m.t, units=quant.unit("degC_above_PI"))
    # variable to store whether temperature at current timestep exceeds tipping threshold
    m.tipped_AWSI = Var(m.t)
    # variable to store whether threshold has been crossed at any previous timestep
    m.tipped_state_AWSI = Var(m.t)
    m.AWSI_threshold = Param(doc="::tippingpoints.AWSI.threshold")
    

    constraints = [
            GlobalEquation(
                m.tipping_temps_AWSI,
                lambda m, t: (
                    calc_global_temp_AWSI(
                        m.tipped_state_AWSI[t-1],
                        m.AWSI_threshold,
                        m,
                    )
                    if t > 0
                    else 0
                ),
            ),

            GlobalEquation(
                m.tipped_AWSI,
                lambda m, t: (
                    check_tipped_AWSI(
                        m.temperature[t-1],
                        m.AWSI_threshold,
                        m,
                    )  
                    if t > 0
                    else 0
                ),
            ),

            GlobalEquation(
                m.tipped_state_AWSI,
                lambda m, t: (
                    check_tipped_state_AWSI(
                        m.tipped_AWSI[t-1],
                        m.tipped_state_AWSI[t-1],
                        m,
                    )
                    if t > 0
                    else 0
                ),
            ),
        ]

    return constraints



def get_LABC_constraints(m: AbstractModel):
    # variable for additional GMST temperature anomaly due to LABC tipping element
    m.tipping_temps_LABC = Var(m.t, units=quant.unit("degC_above_PI"))
    # variable to store whether temperature at current timestep exceeds tipping threshold
    m.tipped_LABC = Var(m.t)
    # variable to store whether threshold has been crossed at any previous timestep
    m.tipped_state_LABC = Var(m.t)
    m.LABC_threshold = Param(doc="::tippingpoints.LABC.threshold")
    

    constraints = [
            GlobalEquation(
                m.tipping_temps_LABC,
                lambda m, t: (
                    calc_global_temp_LABC(
                        m.tipped_state_LABC[t-1],
                        m.LABC_threshold,
                        m,
                    )
                    if t > 0
                    else 0
                ),
            ),

            GlobalEquation(
                m.tipped_LABC,
                lambda m, t: (
                    check_tipped_LABC(
                        m.temperature[t-1],
                        m.LABC_threshold,
                        m,
                    )
                    if t > 0
                    else 0
                ),
            ),

            GlobalEquation(
                m.tipped_state_LABC,
                lambda m, t: (
                    check_tipped_state_LABC(
                        m.tipped_LABC[t-1],
                        m.tipped_state_LABC[t-1],
                        m,
                    )
                    if t > 0
                    else 0
                ),
            ),
        ]

    return constraints



def get_PFAT_constraints(m: AbstractModel):
    # variable for additional CO2 emissions anomaly due to PFAT tipping element
    m.tipping_emis_PFAT = Var(m.t, units=quant.unit("emissions_unit"))
    # variable to store whether temperature at current timestep exceeds tipping threshold
    m.tipped_PFAT = Var(m.t)
    # variable to store whether threshold has been crossed at any previous timestep
    m.tipped_state_PFAT = Var(m.t)
    # degree of severity quantile for the effects of crossing the PFAT tipping threshold
    # user can specify value as 0.05, 0.5, or 0.95 (from confidence interval)
    m.PFAT_severity_quantile = Param(doc="::tippingpoints.PFAT.severity_quantile")
    # temperature to use as tipping threshold
    m.PFAT_threshold = Param(doc="::tippingpoints.PFAT.threshold")


    constraints = [
        GlobalEquation(
            m.tipping_emis_PFAT,
            lambda m, t: (
                calc_global_emis_PFAT(
                    m.temperature[t-1],
                    m.tipped_state_PFAT[t-1],
                    m.PFAT_severity_quantile,
                    m.PFAT_threshold,
                    m.year(t),
                    m,
                )
                if t > 0
                else 0
            ),
        ),

        GlobalEquation(
            m.tipped_PFAT,
            lambda m, t: (
                check_tipped_PFAT(
                    m.temperature[t-1],
                    m.PFAT_threshold,
                    m,
                )
                if t > 0
                else 0
            ),
        ),

        GlobalEquation(
            m.tipped_state_PFAT,
            lambda m, t: (
                check_tipped_state_PFAT(
                    m.tipped_PFAT[t-1],
                    m.tipped_state_PFAT[t-1],
                    m,
                )
                if t > 0
                else 0
            ),
        ),
    ]

    return constraints



###############################
# determines whether current temperature exceeds the tipping threshold
def check_tipped_AMAZ(temp_current, threshold, m: AbstractModel,):

    tipped_new = soft_switch(temp_current - threshold, scale=0.05)

    return tipped_new


###############################
# determines whether the temperature at any previous timestep has exceeded the tipping threshold
def check_tipped_state_AMAZ(tipped, tipped_state_current, m: AbstractModel,):

     tipped_state_new = tipped_state_current + (1 - tipped_state_current)*tipped

     return tipped_state_new



###############################
# calculates the CO2 emission anomaly from exceeding the AMAZ tipping threshold
# uses estimate of 30-75 GtC (Armstrong McKay 2022)
# TODO: only valid to 2100, use other numbers for up to 2300
# TODO: Armstrong McKay suggests that threshold temperature will likely be lower when accounting for
#       the effects of deforestation
def calc_global_emis_AMAZ(
    temp_current,
    tipped_state_current,
    AMAZ_severity_quantile,
    AMAZ_threshold,
    m: AbstractModel,
):

    threshold = AMAZ_threshold

    # how much additional carbon is emitted
    # estimates from Armstrong McKay are between 30 - 75 GtC
    severity = 30.0

    carbon_release = soft_switch(temp_current - threshold) * severity

    # needed to convert from gigatons carbon to gigatons CO2
    CO2_conversion_factor = 44.0 / 12.0

    emis_total = CO2_conversion_factor * carbon_release

    return emis_total



###############################
# determines the tipping state for AMOC
def check_tipped_AMOC(temp_current, threshold, m: AbstractModel,):

    tipped_new = soft_switch(temp_current - threshold, scale=0.05)

    return tipped_new


###############################
# determines whether the temperature at any previous timestep has exceeded the tipping threshold
def check_tipped_state_AMOC(tipped, tipped_state_current, m: AbstractModel,):

    tipped_state_new = tipped_state_current + (1 - tipped_state_current)*tipped

    return tipped_state_new


###############################
# calculates the temperature anomaly from exceeding the AMOC tipping threshold
# uses estimate of 0.54 degrees C of global cooling (Anderson McKay 2022)
def calc_global_temp_AMOC(
    tipped_state_current, AMOC_threshold, m: AbstractModel,
):

    threshold = AMOC_threshold
    
    # temperature anomaly is multiplied by -1.0 because AMOC collapse leads to global cooling
    temp_total = -1.0 * (tipped_state_current * 0.54)
    
    return temp_total



###############################
# determines the tipping state for AWSI
def check_tipped_AWSI(temp_current, threshold, m: AbstractModel,):

    tipped_new = soft_switch(temp_current - threshold, scale=0.05)

    return tipped_new


###############################
# determines whether the temperature at any previous timestep has exceeded the tipping threshold
def check_tipped_state_AWSI(tipped, tipped_state_current, m: AbstractModel,):

    tipped_state_new = tipped_state_current + (1 - tipped_state_current)*tipped

    return tipped_state_new



###############################
# calculates the global temperature anomaly from exceeding the AWSI tipping threshold
def calc_global_temp_AWSI(
    tipped_state_current,
    AWSI_threshold,
    m: AbstractModel,
):

    threshold = AWSI_threshold

    temp_total = (tipped_state_current * 0.60)

    return temp_total



###############################
# determines the tipping state for LABC
def check_tipped_LABC(temp_current, threshold, m: AbstractModel,):

    tipped_new = soft_switch(temp_current - threshold, scale=0.05)

    return tipped_new


###############################
# determines whether the temperature at any previous timestep has exceeded the tipping threshold
def check_tipped_state_LABC(tipped, tipped_state_current, m: AbstractModel,):

    tipped_state_new = tipped_state_current + (1 - tipped_state_current)*tipped

    return tipped_state_new



###############################
# calculates the temperature anomaly from exceeding the LABC tipping threshold
# uses estimate of 0.46 degrees C of global cooling in total (Anderson McKay 2022)
def calc_global_temp_LABC(
    tipped_state_current, LABC_threshold, m: AbstractModel,
):

    threshold = LABC_threshold

    # temperature anomaly is multiplied by -1.0 because LABC leads to global cooling
    temp_total = -1.0 * (tipped_state_current * 0.46)

    return temp_total



###############################
# determines the tipping state for PFAT
def check_tipped_PFAT(temp_current, threshold, m: AbstractModel,):

    tipped_new = soft_switch(temp_current - threshold, scale=0.05)

    return tipped_new



###############################
# determines whether the temperature at any previous timestep has exceeded the tipping threshold
def check_tipped_state_PFAT(tipped, tipped_state_current, m: AbstractModel,):

     tipped_state_new = tipped_state_current + (1 - tipped_state_current)*tipped

     return tipped_state_new


###############################
# calculates the global CO2-equivalent emission anomaly from exceeding the PFAT tipping threshold
# uses estimates of carbon-equivalent release from Anderson-McKay (2022)
# the Anderson-McKay estimate includes both carbon and methane release, expressed as carbon-equivalent
# severity quantile corresponds to the range of carbon-equivalent release values provided in this paper
def calc_global_emis_PFAT(
    temp_current,
    tipped_state_current,
    PFAT_severity_quantile,
    PFAT_threshold,
    year_current,
    m: AbstractModel,
):

    # setting temperature threshold at which tipping occurs
    # this value is provided by the stochastic probability draw in run.py
    threshold = PFAT_threshold

    # the variable 'severity' represents the amount of estimated carbon-equivalent release due to PFAT
    # it is calculated based on two factors: the user's severity selection, and the year
    # the literature estimate for the carbon release value also increases after the year 2100

    # Turetsky et al. 2020: under RCP4.5, 2.3 PgC per degree C pre 2100, 11.6 PgC per degree C after 2100
    # Schuur et al. 2022: 55-232 PgCO2e *cumulative* by 2100, depending on warming scenario
    # Anderson-McKay middle value: 10.5 PgC per degree C pre 2100
    severity = 10.5

    """
    # if the year is 2100 or before
    if (year_current <= 2100):
        # if the severity quantile is the 5th percentile
        if (PFAT_severity_quantile == 0.05):
            severity = 7.0
        # if the severity quantile is the 95th percentile    
        elif (PFAT_severity_quantile == 0.95):
            severity = 14.0
         
    # if the year is after 2100
    if (year_current > 2100):
        # if the severity quantile is the 50th percentile
        if (PFAT_severity_quantile == 0.5):
            severity = 26.5
        # if the severity quantile is the 5th percentile
        elif (PFAT_severity_quantile == 0.05):
            severity = 18.0
        # if the severity quantile is the 95th percentile
        elif (PFAT_severity_quantile == 0.95):
            severity = 35.0
    """
    # we treat the range of carbon release values in Anderson-McKay as a 95% confidence interval
    # these values are valid up until the year 2100
    # units are GtC released per degree C increase above pre-industrial mean temperature
    # carbon released is proportional to the amount by which the current temperature exceeds
    # the tipping threshold
    carbon_release = soft_switch(temp_current - threshold) * severity
    
    # conversion factor to convert carbon to CO2 (molecular weight of CO2 / molecular weight of C)
    CO2_conversion_factor = 44.0 / 12.0

    # temperature increase above PFAT threshold multiplied by amount of carbon release
    # this is then multiplied by a conversion factor to get value in terms of CO2
    emis_total = CO2_conversion_factor * carbon_release

    return emis_total


