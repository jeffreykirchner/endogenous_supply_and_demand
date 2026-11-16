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

        pixi_suppliers[i] = {};

        let supplier_container = new PIXI.Container();
        // house_container.eventMode = 'passive';
        supplier_container.zIndex = 200;
        
        supplier_container.position.set(parameter_set_supplier.x, parameter_set_supplier.y)

        //supplier background
        let supplier_sprite = PIXI.Sprite.from(app.pixi_textures["safe_closed_tex"]);
        supplier_sprite.anchor.set(0.5);

        //crack time label
        let crack_time_label = new PIXI.Text({text:`Crack Time: ${parameter_set_supplier.transfer_length.toString()}s`, style:{
            fontFamily: 'Arial',
            fontSize: 30,
            fill: 'white',
        }});
        // owner_label.eventMode = 'passive'; 
        crack_time_label.anchor.set(.5, 1);
        crack_time_label.position.set(0, -supplier_sprite.height/2 - 5);

        //crack cost label
        let crack_cost_label = new PIXI.Text({text:`Crack Cost: ${parameter_set_supplier.cost.toString()}¢`, style:{
            fontFamily: 'Arial',
            fontSize: 30,
            fill: 'white',
        }});
        // owner_label.eventMode = 'passive'; 
        crack_cost_label.anchor.set(.5, 0);
        crack_cost_label.position.set(0, -supplier_sprite.height/2 - 70);

        supplier_container.addChild(supplier_sprite);
        supplier_container.addChild(crack_time_label);
        supplier_container.addChild(crack_cost_label);

        pixi_suppliers[i].supplier_container = supplier_container;
        

        pixi_container_main.addChild(pixi_suppliers[i].supplier_container);
      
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
      }
},