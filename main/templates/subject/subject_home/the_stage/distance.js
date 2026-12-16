get_remaining_fuel_value : function get_remaining_fuel_value()
{
    let travel_value = app.session.parameter_set.max_travel_value * (app.get_distance_percent()/100);

    //round to 1 decimal place
    travel_value = Math.round(travel_value * 10) / 10;
    let value =  Math.round(travel_value * 10) / 10;
    return value.toFixed(1) + "¢";
},

get_remaining_fuel_percent : function get_remaining_fuel_percent()
{
    if(!app.session || !app.session.started) return "---";

    return app.get_distance_percent().toFixed(1) + "%";
},

get_distance_percent : function get_distance_percent()
{
    if(!app.session || !app.session.started) return 0.0;

    let local_player = app.session.world_state.session_players[app.session_player.id];
    let distance_percent = ((app.session.parameter_set.max_travel_distance-local_player.distance_traveled) / app.session.parameter_set.max_travel_distance) * 100;
    
    if(distance_percent < 0) distance_percent = 0;

    //round to 1 decimal place
    return Math.round(distance_percent * 10) / 10
},