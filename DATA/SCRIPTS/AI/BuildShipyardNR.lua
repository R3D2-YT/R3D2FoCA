-- R3D2FoCA: written for the shipyard AI (2026-12-01)
require("pgevents")

-- Galactic only: builds an NR_Shipyard (New Republic Shipyard) at the goal's planet.
-- Galactic shipyards have no tactical build lists, so they never produce ships mid-battle.

function Definitions()
	DebugMessage("%s -- In Definitions", tostring(Script))

	Category = "Build_Shipyard_NR"
	IgnoreTarget = true
	TaskForce = {
	{
		"BaseForce",
		"NR_Shipyard = 1"
	}
	}

	DebugMessage("%s -- Done Definitions", tostring(Script))
end

function BaseForce_Thread()
	DebugMessage("%s -- In BaseForce_Thread.", tostring(Script))

	Sleep(1)
	AssembleForce(BaseForce)

	BaseForce.Set_Plan_Result(true)
	DebugMessage("%s -- BaseForce done!", tostring(Script))
	ScriptExit()
end

function BaseForce_Production_Failed(tf, failed_object_type)
	DebugMessage("%s -- Abandoning plan owing to production failure.", tostring(Script))
	ScriptExit()
end
