import { request } from "@utils";

export interface VerifyPingData {
  pong: boolean;
  username: string;
}

const API_PATH = "/verify";

const VerifyAPI = {
  /** M1 探针：验证插件路由、权限与统一响应包装 */
  ping() {
    return request<ApiResponse<VerifyPingData>>({
      url: `${API_PATH}/ping`,
      method: "get",
    });
  },
};

export default VerifyAPI;
