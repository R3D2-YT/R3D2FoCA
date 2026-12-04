-- $Id: //depot/Projects/StarWars/Run/Data/Scripts/AI/SpaceMode/TacticalMultiplayerBuildSpaceUnitsGeneric.lua#11 $
--/////////////////////////////////////////////////////////////////////////////////////////////////
--
-- (C) Petroglyph Games, Inc.
--
--
--  *****           **                          *                   *
--  *   **          *                           *                   *
--  *    *          *                           *                   *
--  *    *          *     *                 *   *          *        *
--  *   *     *** ******  * **  ****      ***   * *      * *****    * ***
--  *  **    *  *   *     **   *   **   **  *   *  *    * **   **   **   *
--  ***     *****   *     *   *     *  *    *   *  *   **  *    *   *    *
--  *       *       *     *   *     *  *    *   *   *  *   *    *   *    *
--  *       *       *     *   *     *  *    *   *   * **   *   *    *    *
--  *       **       *    *   **   *   **   *   *    **    *  *     *   *
-- **        ****     **  *    ****     *****   *    **    ***      *   *
--                                          *        *     *
--                                          *        *     *
--                                          *       *      *
--                                      *  *        *      *
--                                      ****       *       *
--
--/////////////////////////////////////////////////////////////////////////////////////////////////
-- C O N F I D E N T I A L   S O U R C E   C O D E -- D O   N O T   D I S T R I B U T E
--/////////////////////////////////////////////////////////////////////////////////////////////////
--
--              $File: //depot/Projects/StarWars/Run/Data/Scripts/AI/SpaceMode/TacticalMultiplayerBuildSpaceUnitsGeneric.lua $
--
--    Original Author: James Yarrow
--
--            $Author: Steve_Copeland $
--
--            $Change: 34987 $
--
--          $DateTime: 2005/12/12 21:23:52 $
--
--          $Revision: #11 $
--
--/////////////////////////////////////////////////////////////////////////////////////////////////

require("pgevents")


function Definitions()
	
	Category = "Tactical_Multiplayer_Build_Space_Units_Generic"
	IgnoreTarget = true
	TaskForce = {
		{"ReserveForce"
		,"RS_Level_Two_Starbase_Upgrade | RS_Level_Three_Starbase_Upgrade | RS_Level_Four_Starbase_Upgrade | RS_Level_Five_Starbase_Upgrade = 0,1"
		,"ES_Level_Two_Starbase_Upgrade | ES_Level_Three_Starbase_Upgrade | ES_Level_Four_Starbase_Upgrade | ES_Level_Five_Starbase_Upgrade = 0,1"
		,"ZeroCommand_ES_Level_Two_Starbase_Upgrade | ZeroCommand_ES_Level_Three_Starbase_Upgrade | ZeroCommand_ES_Level_Four_Starbase_Upgrade | ZeroCommand_ES_Level_Five_Starbase_Upgrade = 0,1"
		,"Pentastar_ES_Level_Two_Starbase_Upgrade | Pentastar_ES_Level_Three_Starbase_Upgrade | Pentastar_ES_Level_Four_Starbase_Upgrade | Pentastar_ES_Level_Five_Starbase_Upgrade = 0,1"
		,"Zsinj_ES_Level_Two_Starbase_Upgrade | Zsinj_ES_Level_Three_Starbase_Upgrade | Zsinj_ES_Level_Four_Starbase_Upgrade | Zsinj_ES_Level_Five_Starbase_Upgrade = 0,1"
		,"Eriadu_ES_Level_Two_Starbase_Upgrade | Eriadu_ES_Level_Three_Starbase_Upgrade | Eriadu_ES_Level_Four_Starbase_Upgrade | Eriadu_ES_Level_Five_Starbase_Upgrade = 0,1"
		,"Maldrood_ES_Level_Two_Starbase_Upgrade | Maldrood_ES_Level_Three_Starbase_Upgrade | Maldrood_ES_Level_Four_Starbase_Upgrade | Maldrood_ES_Level_Five_Starbase_Upgrade = 0,1"
		,"Rebel_X-Wing_Squadron | Rebel_E-Wing_Squadron | Pirate_Fighter_Squadron | Tie_Fighter_Squadron | Y-Wing_Squadron | Tie_Bomber_Squadron | A_Wing_Squadron | Corellian_Corvette | Tartan_Patrol_Cruiser | IPV1_SYSTEM_PATROL_CRAFT | Corellian_Gunboat | JEDI_CRUISER_R | JEDI_CRUISER_E | Broadside_Class_Cruiser | Marauder_Missile_Cruiser | Nebulon_B_Frigate | Acclamator_Assault_Ship | PIRATE_FRIGATE | Alliance_Assault_Frigate | Victory_Destroyer | Interdictor_Cruiser | Calamari_Cruiser | MC80B_Cruiser | Starhawk_Battlecruiser | Nebula_Star_Destroyer | Endurance_Fleet_Carrier | Star_Destroyer | Fleet_Com_Rebel_Team | Fleet_Com_Empire_Team | Boba_Fett_Team_Space_MP | Accuser_Star_Destroyer | Darth_Team_Space_MP | Home_One | Han_Solo_Team_Space_MP | Red_Squadron | Sundered_Heart | TIE_Scout_Squadron | TIE_Defender_Squadron | Admonitor_Star_Destroyer | Rogue_Squadron_Space | TIE_Brute_Squadron | TIE_Interceptor_Squadron_Pentastar | TIE_Raptor_Squadron | TIE_Interceptor_Squadron | TIE_Avenger_Squadron | TIE_Phantom_Squadron | Quasar_Carrier | E_Lancer | B-Wing_Squadron | Quasar_Carrier_Rebel | Lancer_Zero_Command | Raider_II_Zero_Command | TIE_Avenger_Squadron_Zero_Command | Broadside_Class_Cruiser_Pentastar | Pentastar_Lancer | Raider_I | Raider_II | TIE_Defender_Squadron_Pentastar | Zsinj_Crusader_Gunship | Zsinj_Lancer | Zsinj_Raider | Zsinj_Skipray_Squadron | E_Arquitens | E_Dreadnought | Strike | Ton_Falk_Carrier | Vindicator_Cruiser | Gladiator | Alliance_Assault_Frigate_MKI | MC30_Frigate | MC40 | Arquitens_Zero_Command | E_Carrack | Gladiator_Zero_Command | Interdictor_Zero_Command | NebulonB_Zero_Command | Strike_Zero_Command | Victory_Destroyer_I_ZeroCommand | Vindicator_Zero_Command | Acclamator_Assault_Ship_Pentastar | Enforcer_Cruiser | Gladiator_Pentastar | Interdictor_Pentastar | Pentastar_Arquitens | Pentastar_Carrack | Pentastar_Imperial_Support_Cruiser | ZeroCommand_Imperial_Support_Cruiser | Pentastar_Munificent | Strike_Pentastar | Venator_Destroyer_Pentastar | Zsinj_Carrack | Zsinj_Dreadnought | Zsinj_Interceptor4_Frigate | Zsinj_Nebulon_B | Zsinj_Quasar_Carrier | Zsinj_Strike | Zsinj_Vengeance_Frigate | Zsinj_Victory_Destroyer_I | Venator_Destroyer | Victory_Destroyer_I_E | Invincible_E | Star_Destroyer_E | Star_Destroyer_II_E | Tector_Star_Destroyer_E | Dauntless | Calamari_Cruiser_Home_One | Star_Destroyer_ZeroCommand | Tector_ZeroCommand | Star_Destroyer_II_Pentastar | Tyrant_Pentastar | Zsinj_Invincible | Zsinj_Krayt_Destroyer | Zsinj_Star_Destroyer | Zsinj_Star_Destroyer_II | Maldrood_Acclamator | Maldrood_Dreadnought | Neutron_Star_Bulk_Cruiser | Maldrood_Gladiator | Maldrood_Lancer | Maldrood_Star_Destroyer | Maldrood_Star_Destroyer_II | Maldrood_Strike | Maldrood_TIE_Avenger_Squadron | Maldrood_TIE_Scout_Squadron | Maldrood_Tartan_Patrol_Cruiser | Maldrood_Tector | Maldrood_Ton_Falk_Carrier | Victory_Destroyer_Crimson_Command | Maldrood_TIE_Interceptor_Squadron | Maldrood_Arquitens | Maldrood_Carrack | Zsinj_Interdictor | Maldrood_Interdictor | Eriadu_Acclamator | Eriadu_Dreadnought | Eriadu_Gladiator | Eriadu_Interdictor | Eriadu_Raider | Eriadu_Star_Destroyer | Eriadu_Star_Destroyer_II | Eriadu_TIE_Defender_Squadron | Eriadu_TIE_Interceptor_Squadron | Eriadu_TIE_Scout_Squadron | Eriadu_Venator | Eriadu_Victory_Destroyer_I | Eriadu_Praetor_Battlecruiser | Imperial_Support_Cruiser | Missile_Boat_Squadron | Maldrood_Missile_Boat_Squadron | Eriadu_Missile_Boat_Squadron | Preybird_Squadron | Procursator_Star_Destroyer | Pentastar_Procursator | Eriadu_Procursator | Nebulon_C_Frigate | Resurgent_Battlecruiser | MC85_Star_Cruiser | Rebel_T-70_X-Wing_Squadron | Mandator_IV_Star_Dreadnought | Velox_Frigate | ZeroCommand_Velox_Frigate | Eriadu_Velox_Frigate | Eidolon_Strike_Cruiser | Pentastar_Eidolon | Eriadu_Eidolon | Zsinj_Interdictor_Strike | Maldrood_Interdictor_Strike = 0,3"}
	}
	RequiredCategories = {"Fighter | Bomber | Corvette | Frigate | Capital | SpaceHero"}
	AllowFreeStoreUnits = false

end

function ReserveForce_Thread()
			
	BlockOnCommand(ReserveForce.Produce_Force())
	ReserveForce.Set_Plan_Result(true)
	ReserveForce.Set_As_Goal_System_Removable(false)
		
	-- Give some time to accumulate money.
	tech_level = PlayerObject.Get_Tech_Level()
	min_credits = 2000
	if tech_level == 1 then
		min_credits = 3000
	elseif tech_level >= 2 then
		min_credits = 4000
	end
	
	max_sleep_seconds = 80
	current_sleep_seconds = 0
	while (PlayerObject.Get_Credits() < min_credits) and (current_sleep_seconds < max_sleep_seconds) do
		current_sleep_seconds = current_sleep_seconds + 1
		Sleep(1)
	end

	ScriptExit()
end