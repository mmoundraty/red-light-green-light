local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local GameConfig = require(ReplicatedStorage.Shared.GameConfig)

local HardwareService = {}

function HardwareService.sendLightState(lightState: string): boolean
	local request = {
		Url = GameConfig.BackendUrl,
		Method = "POST",
		Headers = {
			["Content-Type"] = "application/json",
		},
		Body = HttpService:JSONEncode({state = lightState})
	}

	local ok, response = pcall(function()
		return HttpService:RequestAsync(request)
	end)

	if (not ok) then
		warn("Could not send light state:", response)
		return false
	end

	return response.Success
end

return HardwareService
