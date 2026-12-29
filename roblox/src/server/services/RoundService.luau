local ReplicatedStorage = game:GetService("ReplicatedStorage")
local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local RoundState = require(ReplicatedStorage.Shared.RoundState)

local RoundService = {}

function RoundService.start()
	while true do
		print("GREEN LIGHT")
		task.wait(GameConfig.LightDurationSeconds)
		print("RED LIGHT")
		task.wait(GameConfig.LightDurationSeconds)
		-- TODO Part 6: send each light state to the hardware.
	end
end

return RoundService
