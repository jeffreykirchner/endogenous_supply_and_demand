/**
 * setup consumer    objects
 */
setup_pixi_consumers: function setup_pixi_consumers()
{
    let world_state = app.session.world_state;

    for(const i in world_state.session_consumers_order)
    {
        let session_consumer_id = world_state.session_consumers_order[i];

        let session_consumer = world_state.session_consumers[session_consumer_id.toString()];
        let parameter_set_consumer = app.session.parameter_set.parameter_set_consumers[session_consumer_id.toString()];

        pixi_consumers[session_consumer_id] = {};

        let consumer_container = new PIXI.Container();
        let sprite_container = new PIXI.Container();
        // sprite_container.eventMode = 'passive';
        consumer_container.zIndex = 200;
        
        consumer_container.position.set(parameter_set_consumer.x, parameter_set_consumer.y)

        //consumer background
        let consumer_sprite = PIXI.Sprite.from(app.pixi_textures["consumer_tex"]);
        consumer_sprite.anchor.set(1,0);

        //open time label
        let open_time_label = new PIXI.Text({text:`Transaction Time: ${parameter_set_consumer.transfer_length.toString()}s`, style:{
            fontFamily: 'Arial',
            fontSize: 30,
            fill: 'white',
        }});
        // owner_label.eventMode = 'passive'; 
        open_time_label.anchor.set(.5, 1);
        open_time_label.position.set(0, -consumer_sprite.height/2 - 5);

        //open value label
        let value_label = new PIXI.Text({text:`Value: ${parameter_set_consumer.value.toString()}¢`, style:{
            fontFamily: 'Arial',
            fontSize: 30,
            fill: 'white',
        }});

        // owner_label.eventMode = 'passive'; 
        value_label.anchor.set(.5, 0);
        value_label.position.set(0, -consumer_sprite.height/2 - 70);

        sprite_container.addChild(consumer_sprite);
        sprite_container.y = -sprite_container.height/2;
        sprite_container.x = sprite_container.width/2;

        consumer_container.addChild(sprite_container);

        consumer_container.addChild(value_label);
        consumer_container.addChild(open_time_label);

        pixi_consumers[session_consumer_id].consumer_container = consumer_container;
        pixi_consumers[session_consumer_id].sprite_container = sprite_container;

        pixi_consumers[session_consumer_id].consumer_sprite = consumer_sprite;
        
        pixi_consumers[session_consumer_id].open_time_label = open_time_label;
        pixi_consumers[session_consumer_id].value_label = value_label;

        pixi_consumers[session_consumer_id].bounding_box = consumer_container.getBounds();
        
        pixi_container_main.addChild(pixi_consumers[session_consumer_id].consumer_container);
      
    }

    app.update_pixi_consumers();
},

/**
 * update consumer objects
 */
update_pixi_consumers: function update_pixi_consumers()
{
    let world_state = app.session.world_state;
    for(const i in world_state.session_consumers_order)
    {
        let session_consumer_id = world_state.session_consumers_order[i];
        let session_consumer = world_state.session_consumers[session_consumer_id];
        let parameter_set_consumer = app.session.parameter_set.parameter_set_consumers[session_consumer_id];

        pixi_consumers[session_consumer_id].value_label.text = `Value: ${parameter_set_consumer.value.toString()}¢`;
        if(session_consumer.status == "bought")
        {
             pixi_consumers[session_consumer_id].value_label.text += ` (bought)`;
        }
    }
},

/**
 * send click to sell to the consumer
 */
send_consumer_sale: function send_consumer_sale(session_consumer_id)
{
    if(app.working) return;

    app.working = true;

    let session_player = app.session.world_state.session_players[app.session_player.id.toString()];

    app.send_message("consumer_sale", 
                     {"session_consumer_id" : session_consumer_id,
                      "current_location" : session_player.current_location,
                      "target_location" : session_player.target_location},
                     "group"); 
},

/**
 * take result of consumer click from server
 */
take_update_consumer_sale: function take_update_consumer_sale(message_data)
{
    let world_state = app.session.world_state;
    let session_player_id = message_data.session_player_id;
    let session_player = world_state.session_players[session_player_id.toString()];

    app.working = false;

    if(message_data.status == "success")
    {
        
        let session_consumer_id = message_data.session_consumer_id;
        let session_consumer = world_state.session_consumers[session_consumer_id.toString()];
        let parameter_set_consumer = app.session.parameter_set.parameter_set_consumers[session_consumer_id.toString()];
       
        session_consumer.status = message_data.session_consumer.status;
        session_consumer.current_working_player = message_data.session_consumer.current_working_player;
        session_consumer.time_remaining = message_data.session_consumer.time_remaining;

        session_player.frozen = message_data.session_player.frozen;
        session_player.tractor_beam_target = message_data.session_player.tractor_beam_target;
        session_player.interaction = message_data.session_player.interaction;

        app.update_pixi_consumers();
        app.update_player_inventory();
    }
    else
    {
        if(app.is_subject && session_player_id==app.session_player.id)
        {
             app.add_text_emitters(`Error: ${message_data.error_message}`,
                                    session_player.current_location.x, 
                                    session_player.current_location.y,
                                    session_player.current_location.x,
                                    session_player.current_location.y-100,
                                    0xFFFFFF,
                                    28,
                                    null);
        }
    } 
},

/**
 * take the result of consumer sale once the sale process is complete from the server
 */
take_update_consumer_sale_complete : function take_update_consumer_sale_complete(message_data)
{
    let world_state = app.session.world_state;

    let session_player_id = message_data.session_player_id;
    let session_player = world_state.session_players[session_player_id.toString()];

    let session_consumer_id = message_data.session_consumer_id;
    let session_consumer = world_state.session_consumers[session_consumer_id.toString()];
    let parameter_set_consumer = app.session.parameter_set.parameter_set_consumers[session_consumer_id.toString()];

    let pixi_consumer = pixi_consumers[session_consumer_id];
    
    session_consumer.status = message_data.session_consumer.status;
    session_consumer.current_working_player = message_data.session_consumer.current_working_player;
    // session_consumer.time_remaining = message_data.session_consumer.time_remaining;

    session_player.inventory = message_data.session_player.inventory;
    session_player.consumer_id = message_data.session_player.consumer_id;

    let consumer_location = {x:parameter_set_consumer.x, 
                             y:parameter_set_consumer.y};

    let elements = [];

    let element_1 = {source_change:`+${parameter_set_consumer.value}¢, -`,
                     target_change:`-${parameter_set_consumer.value}¢, +`, 
                     texture:app.pixi_textures["cherry_tex"]}

    elements.push(element_1);

    app.add_transfer_beam(session_player.current_location, 
                          consumer_location,
                          elements,
                          true,
                          true);

    app.update_player_inventory();
},