
import logging
import math
import json

from datetime import datetime, timedelta

from django.utils.html import strip_tags

from main.globals.validate_input import is_non_negative_float
from main.models import SessionPlayer
from main.models import Session
from main.models import SessionEvent

from main.globals import ExperimentPhase
from main.globals import is_non_negative

import main

class SubjectUpdatesMixin():
    '''
    subject updates mixin for staff session consumer
    '''

    async def chat(self, event):
        '''
        take chat from client
        '''    
        if self.controlling_channel != self.channel_name:
            return    
       
        logger = logging.getLogger(__name__) 
        # logger.info(f"take chat: Session ")
        
        status = "success"
        error_message = ""
        player_id = None

        if status == "success":
            try:
                player_id = self.session_players_local[event["player_key"]]["id"]
                event_data = event["message_text"]
                current_location = event_data["current_location"]
            except:
                logger.warning(f"chat: invalid data, {event['message_text']}")
                status = "fail"
                error_message = "Invalid data."
        
        target_list = [player_id]

        if status == "success":
            if not self.world_state_local["started"] or \
            self.world_state_local["finished"] or \
            self.world_state_local["current_experiment_phase"] != ExperimentPhase.RUN:
                logger.warning(f"take chat: failed, session not started, finished, or not in run phase")
                status = "fail"
                error_message = "Session not started."
        
        result = {"status": status, "error_message": error_message}
        result["sender_id"] = player_id

        if status == "success":
            session_player = self.world_state_local["session_players"][str(player_id)]
            session_player["current_location"] = current_location
            
            result["text"] = strip_tags(event_data["text"])
            result["nearby_players"] = []

            #format text for chat bubbles
            # wrapper = TextWrapper(width=13, max_lines=6)
            # result['text'] = wrapper.fill(text=result['text'])

            #find nearby players
            session_players = self.world_state_local["session_players"]
            for i in session_players:
                if i != str(result["sender_id"]):
                    source_pt = [session_players[str(result["sender_id"])]["current_location"]["x"], session_players[str(result["sender_id"])]["current_location"]["y"]]
                    target_pt = [session_players[i]["current_location"]["x"], session_players[i]["current_location"]["y"]]
                    
                    if math.dist(source_pt, target_pt) <= 1000:
                        result["nearby_players"].append(i)

            self.session_events.append(SessionEvent(session_id=self.session_id, 
                                                    session_player_id=result["sender_id"],
                                                    type="chat",
                                                    period_number=self.world_state_local["current_period"],
                                                    time_remaining=self.world_state_local["time_remaining"],
                                                    data=result))
            
            target_list = self.world_state_local["session_players_order"]

        await self.send_message(message_to_self=None, message_to_group=result,
                                message_type=event['type'], send_to_client=False, 
                                send_to_group=True, target_list=target_list)

    async def update_chat(self, event):
        '''
        send chat to clients, if clients can view it
        '''
        event_data = json.loads(event["group_data"])

        await self.send_message(message_to_self=event_data, message_to_group=None,
                                message_type=event['type'], send_to_client=True, send_to_group=False)

    async def update_connection_status(self, event):
        '''
        handle connection status update from group member
        '''
        logger = logging.getLogger(__name__) 
        event_data = event["data"]

        #update not from a client
        if event_data["value"] == "fail":
            if not self.session_id:
                self.session_id = event["session_id"]

            # logger.info(f"update_connection_status: event data {event}, channel name {self.channel_name}, group name {self.room_group_name}")

            if "session" in self.room_group_name:
                #connection from staff screen
                if event["connect_or_disconnect"] == "connect":
                    # session = await Session.objects.aget(id=self.session_id)
                    self.controlling_channel = event["sender_channel_name"]

                    if self.channel_name == self.controlling_channel:
                        # logger.info(f"update_connection_status: controller {self.channel_name}, session id {self.session_id}")
                        await Session.objects.filter(id=self.session_id).aupdate(controlling_channel=self.controlling_channel) 
                        await self.send_message(message_to_self=None, message_to_group={"controlling_channel" : self.controlling_channel},
                                                message_type="set_controlling_channel", send_to_client=False, send_to_group=True)
                else:
                    #disconnect from staff screen
                    pass                   
            return
        
        subject_id = event_data["result"]["id"]

        session_player = await SessionPlayer.objects.aget(id=subject_id)
        event_data["result"]["name"] = session_player.name
        event_data["result"]["student_id"] = session_player.student_id
        event_data["result"]["current_instruction"] = session_player.current_instruction
        event_data["result"]["survey_complete"] = session_player.survey_complete
        event_data["result"]["instructions_finished"] = session_player.instructions_finished

        await self.send_message(message_to_self=event_data, message_to_group=None,
                                message_type=event['type'], send_to_client=True, send_to_group=False)

    async def update_set_controlling_channel(self, event):
        '''
        only for subject screens
        '''
        pass

    async def update_name(self, event):
        '''
        send update name notice to staff screens
        '''

        event_data = event["staff_data"]

        await self.send_message(message_to_self=event_data, message_to_group=None,
                                message_type=event['type'], send_to_client=True, send_to_group=False)

    async def update_next_instruction(self, event):
        '''
        send instruction status to staff
        '''

        event_data = event["staff_data"]

        await self.send_message(message_to_self=event_data, message_to_group=None,
                                message_type=event['type'], send_to_client=True, send_to_group=False)
    
    async def update_finish_instructions(self, event):
        '''
        send instruction status to staff
        '''

        event_data = event["staff_data"]

        await self.send_message(message_to_self=event_data, message_to_group=None,
                                message_type=event['type'], send_to_client=True, send_to_group=False)
    
    async def update_survey_complete(self, event):
        '''
        send survey complete update
        '''
        event_data = event["data"]

        await self.send_message(message_to_self=event_data, message_to_group=None,
                                message_type=event['type'], send_to_client=True, send_to_group=False)

    async def target_location_update(self, event):
        '''
        update target location from subject screen
        '''
        if self.controlling_channel != self.channel_name:
            return
        
        # logger = logging.getLogger(__name__) 
        # logger.info(f"target_location_update: world state controller {self.controlling_channel} channel name {self.channel_name}")
        
        logger = logging.getLogger(__name__)
        
        event_data =  event["message_text"]

        if self.world_state_local["current_experiment_phase"] != ExperimentPhase.RUN:
            return

        try:
            target_location = event_data["target_location"]    
            current_location = event_data["current_location"]
        except KeyError:
            logger.warning(f"target_location_update: invalid location, {event['message_text']}")
            return
            # result = {"value" : "fail", "result" : {"message" : "Invalid location."}}
        
        player_id = self.session_players_local[event["player_key"]]["id"]
        session_player = self.world_state_local["session_players"][str(player_id)]

        if session_player["frozen"] or session_player["tractor_beam_target"]:
            return

        session_player["target_location"] = target_location
        session_player["current_location"] = current_location

        last_update = datetime.strptime(self.world_state_local["last_update"], "%Y-%m-%d %H:%M:%S.%f")
        dt_now = datetime.now()

        if dt_now - last_update > timedelta(seconds=1):
            # logger.info("updating world state")
            self.world_state_local["last_update"] = str(dt_now)
            await self.store_world_state()

            target_locations = {}
            current_locations = {}
            for i in self.world_state_local["session_players"]:
                target_locations[i] = self.world_state_local["session_players"][i]["target_location"]
                current_locations[i] = self.world_state_local["session_players"][i]["current_location"]
            
            data = {"target_locations" : target_locations, "current_locations" : current_locations}

            self.session_events.append(SessionEvent(session_id=self.session_id, 
                                                    session_player_id=player_id,
                                                    type=event['type'],
                                                    period_number=self.world_state_local["current_period"],
                                                    time_remaining=self.world_state_local["time_remaining"],
                                                    data=data))
        
        result = {"value" : "success", 
                  "target_location" : target_location, 
                  "current_location" : current_location,
                  "session_player_id" : player_id}
        
        await self.send_message(message_to_self=None, message_to_group=result,
                                message_type=event['type'], send_to_client=False, 
                                send_to_group=True)

    async def update_target_location_update(self, event):
        '''
        update target location from subject screen
        '''

        event_data = json.loads(event["group_data"])

        await self.send_message(message_to_self=event_data, message_to_group=None,
                                message_type=event['type'], send_to_client=True, send_to_group=False)

    async def tractor_beam(self, event):
        '''
        subject intitates a take interaction
        '''
        if self.controlling_channel != self.channel_name:
            return
        
        logger = logging.getLogger(__name__) 
        
        error_message = []
        status = "success"

        try:
            player_id = self.session_players_local[event["player_key"]]["id"]
            target_player_id = event["message_text"]["target_player_id"]
            interaction_type =  event["message_text"]["interaction_type"]
        except:
            logger.warning(f"tractor_beam: invalid data, {event['message_text']}")
            status = "fail"
            error_message.append({"id":"tractor_beam", "message": "Invalid data, try again."})
        
        #check if on break
        if self.world_state_local["time_remaining"] > self.parameter_set_local["period_length"]:
            status = "fail"
            error_message.append({"id":"field_claim", "message": "You cannot interact during the break."})

        if status == "success":
            source_player = self.world_state_local['session_players'][str(player_id)]
            target_player = self.world_state_local['session_players'][str(target_player_id)]

        # check if players are frozen
        if status == "success":
            if source_player['frozen'] or target_player['frozen']:
                # logger.info(f"tractor_beam: players frozen, {event['message_text']}")
                status = "fail"
                error_message.append({"id":"tractor_beam", "message": "The avatar is not available for an interaction."})

        #check if either player has tractor beam enabled
        if status == "success":
            if source_player['tractor_beam_target'] or target_player['tractor_beam_target']:
                # logger.info(f"tractor_beam: already in an interaction, {event['message_text']}")
                status = "fail"
                error_message.append({"id":"tractor_beam", "message": "The avatar is not available for an interaction."})
        
        #check if player is already interacting or cooling down.
        if status == "success":
            if source_player['interaction'] > 0 or source_player['cool_down'] > 0:
                # logger.info(f"tractor_beam: cooling down, {event['message_text']}")
                status = "fail"
                error_message.append({"id":"tractor_beam", "message": "The avatar is not available for an interaction."})
        
        result = {"status" : status, 
                  "error_message" : error_message, 
                  "source_player_id" : player_id}
        
        if status == "success":
            source_player['frozen'] = True
            target_player['frozen'] = True

            source_player["state"] = "tractor_beam_source"
            source_player["state_payload"] = {}
            
            target_player["state"] = "tractor_beam_target"
            target_player["state_payload"] = {}

            source_player['tractor_beam_target'] = {"type": interaction_type, 
                                                    "id": target_player_id}
            
            source_player['interaction'] = self.parameter_set_local['interaction_length']
            target_player['interaction'] = self.parameter_set_local['interaction_length']

            result["player_id"] = player_id
            result["target_player"] = target_player
            result["source_player"] = source_player

            await self.store_world_state()

            self.session_events.append(SessionEvent(session_id=self.session_id, 
                                                    session_player_id=player_id,
                                                    type="tractor_beam",
                                                    period_number=self.world_state_local["current_period"],
                                                    time_remaining=self.world_state_local["time_remaining"],
                                                    data=result))

        await self.send_message(message_to_self=None, message_to_group=result,
                                message_type=event['type'], send_to_client=False, 
                                send_to_group=True)

    async def update_tractor_beam(self, event):
        '''
        subject activates tractor beam update
        '''

        event_data = json.loads(event["group_data"])

        await self.send_message(message_to_self=event_data, message_to_group=None,
                                message_type=event['type'], send_to_client=True, send_to_group=False)
        
    async def interaction(self, event):
        '''
        subject sends an interaction
        '''
        if self.controlling_channel != self.channel_name:
            return
        
        logger = logging.getLogger(__name__)
        
        error_message = []
        status = "success"
        
        try:
            player_id = self.session_players_local[event["player_key"]]["id"]
            source_player = self.world_state_local['session_players'][str(player_id)]

            target_player_id = event["message_text"]["target_player_id"]
            target_player = self.world_state_local['session_players'][str(target_player_id)]

            interaction_amount_inventory =  event["message_text"]["interaction_amount_inventory"]
            interaction_amount_cash =  event["message_text"]["interaction_amount_cash"]
        except:
            logger.warning(f"interaction: invalid data, {event['message_text']}")
            status = "fail"
            error_message = "Invalid data, try again."

        target_list = [player_id]

        #check if inventory amount, in cherries, is a non-negative integer
        if status == "success":
            if not is_non_negative(interaction_amount_inventory):
                status = "fail"
                error_message = "Invalid Cherry amount."

        #check if cash amount, in cents, is a non-negative integer
        if status == "success":
            if not is_non_negative(interaction_amount_cash):
                status = "fail"
                error_message = "Invalid Cash amount."

        # check if both amounts are zero
        if status == "success":
            if interaction_amount_inventory <= 0 and \
               interaction_amount_cash <= 0:
                status = "fail"
                error_message = "Both Cherry and Cash amounts cannot be zero."

        # check if source player has an interaction in progress
        if status == "success":
            if source_player['interaction'] == 0:
                status = "fail"
                error_message = "You have an interaction in progress."

        #check if target player has an interaction in progress
        if status == "success":
            if target_player['interaction'] == 0:
                status = "fail"
                error_message = "They have an interaction in progress."

        #check source player has enough inventory
        if status == "success":
            if source_player["inventory"] < interaction_amount_inventory:
                status = "fail"
                error_message = "You do not have enough cherries."

        #check source player has enough cash
        if status == "success":
            if source_player["earnings"] < interaction_amount_cash:
                status = "fail"
                error_message = "You do not have enough cash."

        #check if on break
        if status == "success":
            if self.world_state_local["time_remaining"] > self.parameter_set_local["period_length"]:
                status = "fail"
                error_message = "No interactions on break."
        
        result = {"source_player_id": player_id}

        if status != "fail":

            target_player = self.world_state_local['session_players'][str(target_player_id)]

            target_player_id_s = str(target_player_id)
            player_id_s = str(player_id)

            session = await Session.objects.aget(id=self.session_id)
            current_period = await session.aget_current_session_period()
            current_period_id = str(current_period.id)

            if interaction_amount_inventory > 0:
                source_player["inventory"] -= interaction_amount_inventory
                target_player["inventory"] += interaction_amount_inventory

            if interaction_amount_cash > 0:
                source_player["earnings"] -= interaction_amount_cash
                target_player["earnings"] += interaction_amount_cash

            # result["source_player_change"] = f"-{interaction_amount_inventory}"
            # result["target_player_change"] = f"+{interaction_amount_inventory}"

            # current_period.summary_data[player_id_s]["interactions"][target_player_id_s]["cherries_i_sent"] += interaction_amount    
            # current_period.summary_data[target_player_id_s]["interactions"][player_id_s]["cherries_they_sent"] += interaction_amount  

        result["status"] = status
        result["error_message"] = error_message

        if status != "fail":

            result["source_player_inventory"] = source_player["inventory"]
            result["target_player_inventory"] = target_player["inventory"]

            result["source_player_earnings"] = source_player["earnings"]
            result["target_player_earnings"] = target_player["earnings"]

            result["interaction_amount_inventory"] = interaction_amount_inventory
            result["interaction_amount_cash"] = interaction_amount_cash

            result["target_player_id"] = target_player_id

            #clear status
            source_player['interaction'] = 0
            target_player['interaction'] = 0

            source_player['frozen'] = False
            target_player['frozen'] = False

            source_player["cool_down"] = self.parameter_set_local["cool_down_length"]
            source_player['tractor_beam_target'] = None

            await current_period.asave()
            await self.store_world_state()

            self.session_events.append(SessionEvent(session_id=self.session_id, 
                                       session_player_id=player_id,
                                       type="interaction",
                                       period_number=self.world_state_local["current_period"],
                                       time_remaining=self.world_state_local["time_remaining"],
                                       data=result))
            
            target_list = self.world_state_local["session_players_order"]
        
        await self.send_message(message_to_self=None, message_to_group=result,
                                message_type=event['type'], send_to_client=False, 
                                send_to_group=True, target_list=target_list)

    async def update_interaction(self, event):
        '''
        subject send an interaction update
        '''

        event_data = json.loads(event["group_data"])

        await self.send_message(message_to_self=event_data, message_to_group=None,
                                message_type=event['type'], send_to_client=True, send_to_group=False)
    
    async def cancel_interaction(self, event):
        '''
        subject cancels an interaction
        '''

        if self.controlling_channel != self.channel_name:
            return
        
        logger = logging.getLogger(__name__)
        
        error_message = []
        status = "success"

        try:
            player_id = self.session_players_local[event["player_key"]]["id"]
            source_player = self.world_state_local['session_players'][str(player_id)]

            target_player_id = source_player['tractor_beam_target']["id"]
            target_player = self.world_state_local['session_players'][str(target_player_id)]
        except:
            logger.warning(f"interaction: invalid data, {event['message_text']}")
            status = "fail"
            error_message.append({"id":"cancel_interaction", "message": "Invalid data, try again."})

        if source_player['interaction'] == 0:
            return
        
        if status == "success":
            source_player['interaction'] = 0
            target_player['interaction'] = 0

            source_player['frozen'] = False
            target_player['frozen'] = False

            source_player["cool_down"] = self.parameter_set_local["cool_down_length"]

            source_player['tractor_beam_target'] = None

            await self.store_world_state()

        result = {"source_player_id" : player_id, 
                  "target_player_id" : target_player_id, 
                  "value" : status,
                  "error_message" : error_message,}

        if status == "success":

            self.session_events.append(SessionEvent(session_id=self.session_id, 
                                                    session_player_id=player_id,
                                                    type="cancel_interaction",
                                                    period_number=self.world_state_local["current_period"],
                                                    time_remaining=self.world_state_local["time_remaining"],
                                                    data=result))

        await self.send_message(message_to_self=None, message_to_group=result,
                                message_type=event['type'], send_to_client=False,
                                send_to_group=True)

    async def update_cancel_interaction(self, event):
        '''
        subject transfers tokens update
        '''
        event_data = json.loads(event["group_data"])

        await self.send_message(message_to_self=event_data, message_to_group=None,
                                message_type=event['type'], send_to_client=True, 
                                send_to_group=False)
    
    async def update_process_chat_gpt_prompt(self, event):
        '''
        process chat gpt prompt from subject consumer
        '''
        event_data = event["staff_data"]

        await self.send_message(message_to_self=event_data, message_to_group=None,
                                message_type=event['type'], send_to_client=True, send_to_group=False)

    async def update_clear_chat_gpt_history(self, event):
        '''
        clear chat gpt history from subject consumer
        '''
        event_data = event["staff_data"]

        player_id = event_data["session_player_id"]     
        session_player = self.world_state_local["session_players"][str(player_id)]
        parameter_set_player = self.parameter_set_local["parameter_set_players"][str(session_player["parameter_set_player_id"])]

        # store event
        self.session_events.append(SessionEvent(session_id=self.session_id, 
                                    session_player_id=player_id,
                                    type="clear_chat_gpt_history",
                                    period_number=self.world_state_local["current_period"],
                                    time_remaining=self.world_state_local["time_remaining"],
                                    data=event_data,))
    
    async def show_help_doc(self, event):
        '''
        subject requests help doc from subject screen, also show on their group members screens
        '''

        logger = logging.getLogger(__name__)

        event_data =  event["message_text"]
        player_id = self.session_players_local[event["player_key"]]["id"]
        world_state = self.world_state_local
        
        result = {"help_doc" : event_data["help_doc"],
                  "session_player_id" : player_id,
                  "value" : "success"}

        self.session_events.append(SessionEvent(session_id=self.session_id,
                                                    session_player_id=player_id,
                                                    type=event['type'],
                                                    period_number=world_state["current_period"],
                                                    time_remaining=world_state["time_remaining"],
                                                    data=result))

        # logger.info(f"show_help_doc: player {player_id} requested help doc {event_data['help_doc']}")

        await self.send_message(message_to_self=None, message_to_group=result,
                                message_type=event['type'], send_to_client=False,
                                send_to_group=True, target_list=[player_id])
    
    async def update_show_help_doc(self, event):
        '''
        update show help doc from subject screen
        '''

        event_data = json.loads(event["group_data"])

        await self.send_message(message_to_self=event_data, message_to_group=None,
                                message_type=event['type'], send_to_client=True, send_to_group=False)

    async def supplier_open(self, event):
        '''
        subject opens supplier from subject screen, also show on their group members screens
        '''

        logger = logging.getLogger(__name__)

        status = "success"
        error_message = ""

        event_data =  event["message_text"]
        player_id = self.session_players_local[event["player_key"]]["id"]
        world_state = self.world_state_local
        
        session_supplier_id = event_data.get("session_supplier_id", None)
        session_supplier = self.world_state_local["session_suppliers"][str(session_supplier_id)]
        parameter_set_supplier = self.parameter_set_local["parameter_set_suppliers"][str(session_supplier["parameter_set_supplier_id"])]

        session_player = self.world_state_local["session_players"][str(player_id)]

        # check if safe is already being opened
        if status == "success":
            if session_supplier["status"] == "opening":
                status = "fail"
                error_message = "The safe is already being opened."

        #check if safe is already open
        if status == "success":
            if session_supplier["status"] == "open":
                status = "fail"
                error_message = "The safe is already open."

        #check if session player has sold to consumer (they cannot open a safe if they have sold to a consumer)
        if status == "success":
            if len(session_player["consumer_id"]) > 0:
                status = "fail"
                error_message = "You sold to a consumer this period and cannot open a safe."

        #start opening the safe
        if status == "success":
            session_supplier["status"] = "opening"
            session_supplier["current_working_player_id"] = player_id
            session_supplier["time_remaining"] = parameter_set_supplier["transfer_length"]

            session_player["frozen"] = True
            session_player["tractor_beam_target"] = {"type":"supplier", "id":session_supplier_id}
            session_player["current_location"] = event_data["current_location"]
            session_player["target_location"] = event_data["target_location"]
            session_player["interaction"] = parameter_set_supplier["transfer_length"]

        result = {"session_player_id" : player_id,
                  "session_player" : session_player,
                  "session_supplier_id" : session_supplier_id,
                  "session_supplier" : session_supplier,
                  "error_message" : error_message,
                  "status" : status}


        if status == "success":
            await self.store_world_state()

            self.session_events.append(SessionEvent(session_id=self.session_id,
                                                                session_player_id=player_id,
                                                                type=event['type'],
                                                                period_number=world_state["current_period"],
                                                                time_remaining=world_state["time_remaining"],
                                                                data=result))

            await self.send_message(message_to_self=None, message_to_group=result,
                                message_type=event['type'], send_to_client=False,
                                send_to_group=True)
        else:
            await self.send_message(message_to_self=None, message_to_group=result,
                                message_type=event['type'], send_to_client=False,
                                send_to_group=True, target_list=[player_id])

    async def update_supplier_open(self, event):
        '''
        update supplier open from subject screen
        '''

        event_data = json.loads(event["group_data"])

        await self.send_message(message_to_self=event_data, message_to_group=None,
                                message_type=event['type'], send_to_client=True, 
                                send_to_group=False)

    async def consumer_sale(self, event):
        '''
        a subject sells to a consumer from subject screen
        '''

        logger = logging.getLogger(__name__)
        
        status = "success"
        error_message = ""

        event_data =  event["message_text"]
        player_id = self.session_players_local[event["player_key"]]["id"]
        world_state = self.world_state_local

        session_consumer_id = event_data.get("session_consumer_id", None)
        session_consumer = self.world_state_local["session_consumers"][str(session_consumer_id)]
        parameter_set_consumer = self.parameter_set_local["parameter_set_consumers"][str(session_consumer["parameter_set_consumer_id"])]

        session_player = self.world_state_local["session_players"][str(player_id)]

        # check if consumer is already buying from another player
        if status == "success":
            if session_consumer["status"] == "buying":
                status = "fail"
                error_message = "The consumer is already in a transaction."

        #check if the consumer has already purchased this period
        if status == "success":
            if session_consumer["status"] == "bought":
                status = "fail"
                error_message = "The consumer has already purchased this period."

        #check if session player has opened a safe this period (they cannot to sell to a consumer if they have opened a safe)
        if status == "success":
            if len(session_player["good_id"]) > 0:
                status = "fail"
                error_message = "You opened a safe this period and cannot sell to a consumer."

        #check if session player has enough inventory to sell
        if status == "success":
            if session_player["inventory"] == 0:
                status = "fail"
                error_message = "You do not have any cherries to sell."


        #start the transaction with the consumer
        if status == "success":
            session_consumer["status"] = "selling"
            session_consumer["current_working_player_id"] = player_id
            session_consumer["time_remaining"] = parameter_set_consumer["transfer_length"]

            session_player["frozen"] = True
            session_player["tractor_beam_target"] = {"type":"consumer", "id":session_consumer_id}
            session_player["current_location"] = event_data["current_location"]
            session_player["target_location"] = event_data["target_location"]
            session_player["interaction"] = parameter_set_consumer["transfer_length"]

        result = {"session_player_id" : player_id,
                  "session_player" : session_player,
                  "session_consumer_id" : session_consumer_id,
                  "session_consumer" : session_consumer,
                  "error_message" : error_message,
                  "status" : status}


        if status == "success":
            await self.store_world_state()

            self.session_events.append(SessionEvent(session_id=self.session_id,
                                                                session_player_id=player_id,
                                                                type=event['type'],
                                                                period_number=world_state["current_period"],
                                                                time_remaining=world_state["time_remaining"],
                                                                data=result))

            await self.send_message(message_to_self=None, message_to_group=result,
                                message_type=event['type'], send_to_client=False,
                                send_to_group=True)
        else:
            await self.send_message(message_to_self=None, message_to_group=result,
                                message_type=event['type'], send_to_client=False,
                                send_to_group=True, target_list=[player_id])

    async def update_consumer_sale(self, event):
        '''
        update consumer sale from subject screen
        '''

        event_data = json.loads(event["group_data"])

        await self.send_message(message_to_self=event_data, message_to_group=None,
                                message_type=event['type'], send_to_client=True, 
                                send_to_group=False)

    async def distance_traveled(self, event):
        '''
        a subject sends distance traveled from subject screen
        '''
        if self.controlling_channel != self.channel_name:
            return
        
        logger = logging.getLogger(__name__)
        
        try:
            player_id = self.session_players_local[event["player_key"]]["id"]
            distance_traveled = event["message_text"]["distance_traveled"]
        except:
            logger.warning(f"distance_traveled: invalid data, {event['message_text']}")
            return

        session_player = self.world_state_local['session_players'][str(player_id)]
        session_player['distance_traveled'] = distance_traveled

        await self.store_world_state()



                                      
    

                                
        
