/**
 * setup supplier objects
 */
setup_pixi_suppliers: function setup_pixi_suppliers()
{
    let world_state = app.session.world_state;
    for(const i in world_state.session_suppliers_order)
    {
        let session_supplier_id = world_state.session_suppliers_order[i];

        let session_supplier = world_state.session_suppliers[session_supplier_id.toString()];
        let parameter_set_supplier = app.session.parameter_set.parameter_set_suppliers[session_supplier_id.toString()];

        pixi_suppliers[session_supplier_id] = {};

        let supplier_container = new PIXI.Container();
        let sprite_container = new PIXI.Container();
        // sprite_container.eventMode = 'passive';
        supplier_container.zIndex = 200;
        
        supplier_container.position.set(parameter_set_supplier.x, parameter_set_supplier.y)

        //supplier background
        let supplier_closed_sprite = PIXI.Sprite.from(app.pixi_textures["safe_closed_tex"]);
        supplier_closed_sprite.anchor.set(1,0);

        let supplier_open_sprite = PIXI.Sprite.from(app.pixi_textures["safe_open_tex"]);
        supplier_open_sprite.anchor.set(1,0);
        supplier_open_sprite.visible = false;

        //open time label
        let open_time_label = new PIXI.Text({text:`Open Time: ${parameter_set_supplier.transfer_length.toString()}s`, style:{
            fontFamily: 'Arial',
            fontSize: 30,
            fill: 'white',
        }});
        // owner_label.eventMode = 'passive'; 
        open_time_label.anchor.set(.5, 1);
        open_time_label.position.set(0, -supplier_closed_sprite.height/2 - 5);

        //open cost label
        let open_cost_label = new PIXI.Text({text:`Open Cost: ${parameter_set_supplier.cost.toString()}¢`, style:{
            fontFamily: 'Arial',
            fontSize: 30,
            fill: 'white',
        }});
        // owner_label.eventMode = 'passive'; 
        open_cost_label.anchor.set(.5, 0);
        open_cost_label.position.set(0, -supplier_closed_sprite.height/2 - 70);

        sprite_container.addChild(supplier_closed_sprite);
        sprite_container.addChild(supplier_open_sprite);
        sprite_container.y = -sprite_container.height/2;
        sprite_container.x = sprite_container.width/2;

        supplier_container.addChild(sprite_container);

        supplier_container.addChild(open_cost_label);
        supplier_container.addChild(open_time_label);

        pixi_suppliers[session_supplier_id].supplier_container = supplier_container;
        pixi_suppliers[session_supplier_id].sprite_container = sprite_container;

        pixi_suppliers[session_supplier_id].supplier_closed_sprite = supplier_closed_sprite;
        pixi_suppliers[session_supplier_id].supplier_open_sprite = supplier_open_sprite;
        
        pixi_suppliers[session_supplier_id].open_time_label = open_time_label;
        pixi_suppliers[session_supplier_id].open_cost_label = open_cost_label;

        pixi_suppliers[session_supplier_id].bounding_box = supplier_container.getBounds();
        
        pixi_container_main.addChild(pixi_suppliers[session_supplier_id].supplier_container);
      
    }

    app.update_pixi_suppliers();
},

/**
 * update supplier objects
 */
update_pixi_suppliers: function update_pixi_suppliers()
{
    let world_state = app.session.world_state;
    for(const i in world_state.session_suppliers_order)
    {
        let session_supplier_id = world_state.session_suppliers_order[i];
        let session_supplier = world_state.session_suppliers[session_supplier_id];

        if(session_supplier.status == "open")
        {
            pixi_suppliers[session_supplier_id].supplier_closed_sprite.visible = false;
            pixi_suppliers[session_supplier_id].supplier_open_sprite.visible = true;
        }
        else
        {
            pixi_suppliers[session_supplier_id].supplier_closed_sprite.visible = true;
            pixi_suppliers[session_supplier_id].supplier_open_sprite.visible = false;
        }
    }
},

/**
 * send click to open the supplier to server
 */
send_supplier_open: function send_supplier_open(session_supplier_id)
{
    if(app.working) return;

    app.working = true;

    let session_player = app.session.world_state.session_players[app.session_player.id.toString()];

    app.send_message("supplier_open", 
                     {"session_supplier_id" : session_supplier_id,
                      "current_location" : session_player.current_location,
                      "target_location" : session_player.target_location},
                     "group"); 
},

/**
 * take result of supplier click from server
 */
take_update_supplier_open: function take_update_supplier_open(message_data)
{
    let world_state = app.session.world_state;
    let session_player_id = message_data.session_player_id;
    let session_player = world_state.session_players[session_player_id.toString()];

    app.working = false;

    if(message_data.status == "success")
    {
        
        let session_supplier_id = message_data.session_supplier_id;
        let session_supplier = world_state.session_suppliers[session_supplier_id.toString()];
        let parameter_set_supplier = app.session.parameter_set.parameter_set_suppliers[session_supplier_id.toString()];
       
        session_supplier.status = message_data.session_supplier.status;
        session_supplier.current_working_player = message_data.session_supplier.current_working_player;
        session_supplier.time_remaining = message_data.session_supplier.time_remaining;

        session_player.frozen = message_data.session_player.frozen;
        session_player.tractor_beam_target = message_data.session_player.tractor_beam_target;
        session_player.interaction = message_data.session_player.interaction;

        app.update_pixi_suppliers();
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
 * take the result of supplier open once the opening process is complete from the server
 */
take_update_supplier_open_complete: function take_update_supplier_open_complete(message_data)
{
    let world_state = app.session.world_state;

    let session_player_id = message_data.session_player_id;
    let session_player = world_state.session_players[session_player_id.toString()];

    let session_supplier_id = message_data.session_supplier_id;
    let session_supplier = world_state.session_suppliers[session_supplier_id.toString()];
    let parameter_set_supplier = app.session.parameter_set.parameter_set_suppliers[session_supplier_id.toString()];

    let pixi_supplier = pixi_suppliers[session_supplier_id];
    pixi_supplier.supplier_closed_sprite.visible = false;
    pixi_supplier.supplier_open_sprite.visible = true;
    
    session_supplier.status = message_data.session_supplier.status;
    session_supplier.current_working_player = message_data.session_supplier.current_working_player;
    session_supplier.time_remaining = message_data.session_supplier.time_remaining;

    session_player.inventory = message_data.session_player.inventory;

    let supplier_location = {x:parameter_set_supplier.x, 
                             y:parameter_set_supplier.y};

    let elements = [];

    let element_1 = {source_change:"",
                     target_change:`-${parameter_set_supplier.cost}¢, +`, 
                     texture:app.pixi_textures["cherry_tex"]}

    elements.push(element_1);

    app.add_transfer_beam(supplier_location, 
                          session_player.current_location,
                          elements,
                          false,
                          true);

    app.update_player_inventory();
},



