local ReplicatedStorage = game:GetService("ReplicatedStorage")
local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local RoundState = require(ReplicatedStorage.Shared.RoundState)
local HardwareService = require(script.Parent.HardwareService)
local RoundService = {}

function RoundService.start()
	while true do
		print("GREEN LIGHT")
		task.spawn(HardwareService.sendLightState, RoundState.GreenLight)
		task.wait(GameConfig.LightDurationSeconds)
		print("RED LIGHT")
		task.spawn(HardwareService.sendLightState, RoundState.RedLight)
		task.wait(GameConfig.LightDurationSeconds)
	end
end

return RoundService
